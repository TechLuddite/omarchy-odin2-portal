// Raw SYNC_PTR helpers, kept apart from alsa-lib headers.
#include <sound/asound.h>
#include <sys/ioctl.h>
#include <string.h>
#include <errno.h>

long hwptr(int fd)
{
	struct snd_pcm_sync_ptr sp;
	memset(&sp, 0, sizeof(sp));
	sp.flags = SNDRV_PCM_SYNC_PTR_HWSYNC | SNDRV_PCM_SYNC_PTR_APPL | SNDRV_PCM_SYNC_PTR_AVAIL_MIN;
	if (ioctl(fd, SNDRV_PCM_IOCTL_SYNC_PTR, &sp) < 0)
		return -1;
	return (long)sp.s.status.hw_ptr;
}

/* Move appl_ptr forward by frames through SYNC_PTR, in whatever state. */
int bump_appl(int fd, long frames)
{
	struct snd_pcm_sync_ptr sp;
	memset(&sp, 0, sizeof(sp));
	sp.flags = SNDRV_PCM_SYNC_PTR_APPL | SNDRV_PCM_SYNC_PTR_AVAIL_MIN;
	if (ioctl(fd, SNDRV_PCM_IOCTL_SYNC_PTR, &sp) < 0)
		return -errno;
	sp.c.control.appl_ptr += frames;
	sp.flags = SNDRV_PCM_SYNC_PTR_AVAIL_MIN;
	if (ioctl(fd, SNDRV_PCM_IOCTL_SYNC_PTR, &sp) < 0)
		return -errno;
	return 0;
}

