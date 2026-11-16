// Reproducer for the q6apm-dai playback wedge after a stream stop.
// Build: gcc -O2 -Wall -o q6apm-ack-repro 034-q6apm-ack-repro.c 034-q6apm-ack-ioctl.c -lasound -lm -lpthread
// Run:   ./q6apm-ack-repro hw:0,0 [rounds] [stall-ok]
// stall-ok: a stream that stops after a reset is reported, not failed.
#include <alsa/asoundlib.h>
#include <poll.h>
#include <math.h>
#include <time.h>
#include <pthread.h>
#include <unistd.h>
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

static volatile int poke_run;

/* Second thread: keeps moving appl_ptr through SYNC_PTR behind the writer. */
static void *poke(void *arg)
{
	(void)arg;
	while (poke_run) {
		bump_appl(fd, PERIOD);
		usleep(1500);
	}
	return NULL;
}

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
	int stall_ok = argc > 3 && !strcmp(argv[3], "stall-ok");
	int fails = 0, stalls = 0, e;
	snd_pcm_uframes_t bufsz, persz;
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
	snd_pcm_get_params(pcm, &bufsz, &persz);
	printf("geometry: buffer %lu, period %lu\n", bufsz, persz);
	if (bufsz != PERIOD * PERIODS || persz != PERIOD) {
		printf("unexpected geometry\n");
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

	printf("T3 reset while running (5 resets, 100 periods after each)\n");
	for (int i = 0; i < 5 && !fails; i++) {
		struct timespec t0, t1;

		e = snd_pcm_reset(pcm);
		clock_gettime(CLOCK_MONOTONIC, &t0);
		e = play(100);
		clock_gettime(CLOCK_MONOTONIC, &t1);
		double dt = (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) / 1e9;
		printf("  %s after reset %d: play=%d hw_ptr=%ld state=%s, 2.00 s of audio took %.2f s\n",
		       e < 0 ? "STALL" : "ok   ", i, e, hwptr(fd),
		       snd_pcm_state_name(snd_pcm_state(pcm)), dt);
		stalls += e < 0;
		if (e < 0)
			break;
		if (dt < 1.5 || dt > 2.5) {
			printf("  FAIL timing after reset\n");
			fails++;
		}
	}
	snd_pcm_drop(pcm);
	fails += run_ok("restart after reset", 50) < 0;

	printf("T3b reset before start, with two periods written\n");
	if (!fails) {
		snd_pcm_drop(pcm);
		snd_pcm_prepare(pcm);
		fill();
		snd_pcm_writei(pcm, buf, PERIOD);
		fill();
		snd_pcm_writei(pcm, buf, PERIOD);
		printf("  state before reset: %s\n", snd_pcm_state_name(snd_pcm_state(pcm)));
		e = snd_pcm_reset(pcm);
		e = play(100);
		printf("  %s after reset: play=%d hw_ptr=%ld state=%s\n", e < 0 ? "STALL" : "ok   ",
		       e, hwptr(fd), snd_pcm_state_name(snd_pcm_state(pcm)));
		stalls += e < 0;
		snd_pcm_drop(pcm);
		fails += run_ok("restart after early reset", 50) < 0;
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
		fails += e < 0;
		fails += run_ok("restart after drain", 50) < 0;
	}

	printf("T7 drop before start, then move appl_ptr\n");
	if (!fails) {
		snd_pcm_drop(pcm);
		snd_pcm_prepare(pcm);
		fill();
		snd_pcm_writei(pcm, buf, PERIOD);
		fill();
		snd_pcm_writei(pcm, buf, PERIOD);
		snd_pcm_drop(pcm);
		printf("  state after drop: %s\n", snd_pcm_state_name(snd_pcm_state(pcm)));
		for (int i = 0; i < 8; i++) {
			bump_appl(fd, PERIOD);
			usleep(5000);
		}
		fails += run_ok("restart after early drop", 50) < 0;
	}

	printf("T8 full ring queued before start, reset, rewrite, explicit start\n");
	if (!fails) {
		snd_pcm_sw_params_t *sw;

		snd_pcm_sw_params_alloca(&sw);
		snd_pcm_drop(pcm);
		snd_pcm_sw_params_current(pcm, sw);
		snd_pcm_sw_params_set_start_threshold(pcm, sw, 0x7fffffff);
		snd_pcm_sw_params(pcm, sw);
		snd_pcm_prepare(pcm);
		for (int i = 0; i < PERIODS; i++) {
			fill();
			snd_pcm_writei(pcm, buf, PERIOD);
		}
		usleep(300000);
		snd_pcm_reset(pcm);
		for (int i = 0; i < PERIODS; i++) {
			fill();
			snd_pcm_writei(pcm, buf, PERIOD);
		}
		snd_pcm_start(pcm);
		e = play(50);
		printf("  %s after explicit start: play=%d hw_ptr=%ld state=%s\n",
		       e < 0 ? "STALL" : "ok   ", e, hwptr(fd),
		       snd_pcm_state_name(snd_pcm_state(pcm)));
		stalls += e < 0;
		snd_pcm_drop(pcm);
		snd_pcm_sw_params_current(pcm, sw);
		snd_pcm_sw_params_set_start_threshold(pcm, sw, PERIOD * PERIODS);
		snd_pcm_sw_params(pcm, sw);
		fails += run_ok("restart after T8", 50) < 0;
	}

	printf("T9 thirty short streams, each drained\n");
	if (!fails) {
		int bad = 0;

		for (int i = 0; i < 30; i++) {
			snd_pcm_prepare(pcm);
			if (play(6) < 0)
				bad++;
			e = snd_pcm_drain(pcm);
			if (e < 0) {
				printf("  drain %d returned %d (%s)\n", i, e, snd_strerror(e));
				bad++;
			}
		}
		printf("  %d of 30 failed\n", bad);
		fails += bad > 0;
	}

	printf("T10 reset with the queue played out in the second lap\n");
	if (!fails) {
		snd_pcm_sw_params_t *sw;
		snd_pcm_uframes_t boundary;

		snd_pcm_sw_params_alloca(&sw);
		snd_pcm_drop(pcm);
		snd_pcm_sw_params_current(pcm, sw);
		snd_pcm_sw_params_get_boundary(sw, &boundary);
		snd_pcm_sw_params_set_stop_threshold(pcm, sw, boundary);
		snd_pcm_sw_params(pcm, sw);
		snd_pcm_prepare(pcm);
		play(5);
		fill();
		snd_pcm_writei(pcm, buf, 500);
		usleep(400000);
		printf("  before reset: hw_ptr=%ld state=%s\n", hwptr(fd),
		       snd_pcm_state_name(snd_pcm_state(pcm)));
		snd_pcm_reset(pcm);
		e = play(50);
		printf("  %s after reset: play=%d hw_ptr=%ld state=%s\n",
		       e < 0 ? "STALL" : "ok   ", e, hwptr(fd),
		       snd_pcm_state_name(snd_pcm_state(pcm)));
		stalls += e < 0;
		snd_pcm_drop(pcm);
		snd_pcm_sw_params_current(pcm, sw);
		snd_pcm_sw_params_set_stop_threshold(pcm, sw, PERIOD * PERIODS);
		snd_pcm_sw_params(pcm, sw);
		fails += run_ok("restart after T10", 50) < 0;
	}

	printf("T6 resets and prepares while a second thread moves appl_ptr\n");
	if (!fails) {
		pthread_t th;
		int errs = 0;

		poke_run = 1;
		pthread_create(&th, NULL, poke, NULL);
		for (int i = 0; i < 40; i++) {
			if (i % 4 == 3) {
				snd_pcm_drop(pcm);
				snd_pcm_prepare(pcm);
			} else {
				snd_pcm_reset(pcm);
			}
			for (int k = 0; k < 10; k++) {
				fill();
				snd_pcm_sframes_t r = snd_pcm_writei(pcm, buf, PERIOD);
				if (r < 0) {
					errs++;
					snd_pcm_prepare(pcm);
				}
			}
		}
		poke_run = 0;
		pthread_join(th, NULL);
		printf("  done, %d write errors under the race (not counted)\n", errs);
		snd_pcm_drop(pcm);
		fails += run_ok("restart after race", 100) < 0;
	}

	snd_pcm_drop(pcm);
	snd_pcm_close(pcm);
	if (!stall_ok)
		fails += stalls;
	printf("RESULT: %s, stream stalls after reset: %d\n", fails ? "FAIL" : "PASS", stalls);
	return fails ? 1 : 0;
}
