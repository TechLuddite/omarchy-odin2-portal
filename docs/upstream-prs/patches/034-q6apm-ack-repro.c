// Reproducer for the q6apm-dai playback wedge after a stream stop.
// Build: gcc -O2 -Wall -o q6apm-ack-repro 034-q6apm-ack-repro.c 034-q6apm-ack-ioctl.c -lasound -lm
// Run:   ./q6apm-ack-repro hw:0,0 [rounds]
#include <alsa/asoundlib.h>
#include <poll.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RATE 48000
#define CH 2
#define PERIOD 960
#define PERIODS 4

static snd_pcm_t *pcm;
static int fd;
static short buf[PERIOD * CH];
static double phase;

static void fill(void)
{
	for (int i = 0; i < PERIOD; i++) {
		short v = (short)(600.0 * sin(phase));
		phase += 2 * M_PI * 440.0 / RATE;
		for (int c = 0; c < CH; c++)
			buf[i * CH + c] = v;
	}
}

/* Write n periods. Returns 0, or a negative error when a write stalls. */
static int play(int n)
{
	for (int i = 0; i < n; i++) {
		fill();
		int w = snd_pcm_wait(pcm, 1000);
		if (w <= 0) {
			printf("    wait failed: %d (%s)\n", w, w ? snd_strerror(w) : "timeout");
			return w ? w : -ETIMEDOUT;
		}
		snd_pcm_sframes_t r = snd_pcm_writei(pcm, buf, PERIOD);
		if (r < 0) {
			printf("    writei failed: %s\n", snd_strerror((int)r));
			return (int)r;
		}
	}
	return 0;
}

long hwptr(int fd);
int bump_appl(int fd, long frames);

/* Prepare, play n periods, and require hw_ptr to move. */
static int run_ok(const char *what, int n)
{
	int e = snd_pcm_prepare(pcm);
	if (e < 0) {
		printf("  FAIL %s: prepare: %s\n", what, snd_strerror(e));
		return -1;
	}
	e = play(n);
	long h = hwptr(fd);
	if (e < 0 || h <= 0) {
		printf("  FAIL %s: play=%d hw_ptr=%ld state=%s\n", what, e, h,
		       snd_pcm_state_name(snd_pcm_state(pcm)));
		return -1;
	}
	printf("  ok   %s: hw_ptr=%ld\n", what, h);
	return 0;
}

int main(int argc, char **argv)
{
	const char *dev = argc > 1 ? argv[1] : "hw:0,0";
	int rounds = argc > 2 ? atoi(argv[2]) : 10;
	int fails = 0, stalls = 0, e;
	struct pollfd pfd;

	setvbuf(stdout, NULL, _IOLBF, 0);
	e = snd_pcm_open(&pcm, dev, SND_PCM_STREAM_PLAYBACK, 0);
	if (e < 0) {
		printf("open %s: %s\n", dev, snd_strerror(e));
		return 2;
	}
	e = snd_pcm_set_params(pcm, SND_PCM_FORMAT_S16_LE, SND_PCM_ACCESS_RW_INTERLEAVED,
			       CH, RATE, 0, 1000000L * PERIOD * PERIODS / RATE);
	if (e < 0) {
		printf("set_params: %s\n", snd_strerror(e));
		return 2;
	}
	snd_pcm_poll_descriptors(pcm, &pfd, 1);
	fd = pfd.fd;

	printf("T1 plain playback\n");
	fails += run_ok("first stream", 50) < 0;

	printf("T2 drop, then move appl_ptr while stopped (%d rounds)\n", rounds);
	for (int i = 0; i < rounds && !fails; i++) {
		snd_pcm_drop(pcm);
		e = bump_appl(fd, PERIOD);
		printf("  round %d: appl_ptr update after drop returned %d\n", i, e);
		fails += run_ok("restart after drop", 50) < 0;
	}

	printf("T3 reset while running\n");
	if (!fails) {
		e = snd_pcm_reset(pcm);
		printf("  reset returned %d\n", e);
		e = play(50);
		long h = hwptr(fd);
		printf("  %s after reset: play=%d hw_ptr=%ld state=%s\n", e < 0 ? "STALL" : "ok   ",
		       e, h, snd_pcm_state_name(snd_pcm_state(pcm)));
		stalls += e < 0;
		snd_pcm_drop(pcm);
		fails += run_ok("restart after reset", 50) < 0;
	}

	printf("T4 underrun and recovery\n");
	if (!fails) {
		snd_pcm_prepare(pcm);
		play(10);
		usleep(600000);
		printf("  state after starving: %s\n", snd_pcm_state_name(snd_pcm_state(pcm)));
		fails += run_ok("restart after underrun", 50) < 0;
	}

	printf("T5 drain, then restart\n");
	if (!fails) {
		e = snd_pcm_drain(pcm);
		printf("  drain returned %d\n", e);
		fails += run_ok("restart after drain", 50) < 0;
	}

	snd_pcm_drop(pcm);
	snd_pcm_close(pcm);
	printf("RESULT: %s, stream stalls after reset: %d\n", fails ? "FAIL" : "PASS", stalls);
	return fails ? 1 : 0;
}
