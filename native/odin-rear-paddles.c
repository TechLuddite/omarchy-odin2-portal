// SPDX-License-Identifier: MIT
// Original Portal GPIO-to-evdev bridge. Linux GPIO v2 / uinput UAPIs.
// GPIO57=left, GPIO58=right, active low: physically measured on this Portal.
// Pocknix's original Odin 2 GPIO route was a research lead, not board proof.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <linux/gpio.h>
#include <linux/uinput.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static volatile sig_atomic_t stopped;
static void stop(int signal_number) { (void)signal_number; stopped = 1; }
static void fail(const char *what) { perror(what); exit(EXIT_FAILURE); }
static void emit(int fd, unsigned short type, unsigned short code, int value) {
    struct input_event event = {.type = type, .code = code, .value = value};
    if (write(fd, &event, sizeof(event)) != sizeof(event)) fail("uinput write");
}
static void sample(int gpio, int ui) {
    struct gpio_v2_line_values values = {.mask = 3};
    if (ioctl(gpio, GPIO_V2_LINE_GET_VALUES_IOCTL, &values)) fail("GPIO values");
    for (unsigned int i = 0; i < 2; i++)
        emit(ui, EV_KEY, BTN_TRIGGER_HAPPY1 + i, !!(values.bits & (1ULL << i)));
    emit(ui, EV_SYN, SYN_REPORT, 0);
}

int main(void) {
    char model[64] = {0};
    int fd = open("/sys/firmware/devicetree/base/model", O_RDONLY | O_CLOEXEC);
    if (fd < 0 || read(fd, model, sizeof(model) - 1) < 0) fail("Portal model");
    close(fd);
    if (strcmp(model, "AYN Odin 2 Portal")) {
        fputs("Refusing unverified board\n", stderr); return EXIT_FAILURE;
    }
    glob_t chips;
    if (glob("/dev/gpiochip*", 0, NULL, &chips)) fail("GPIO chip enumeration");
    int chip = -1;
    for (size_t i = 0; i < chips.gl_pathc; i++) {
        int candidate = open(chips.gl_pathv[i], O_RDONLY | O_CLOEXEC);
        struct gpiochip_info info = {0};
        if (candidate >= 0 && !ioctl(candidate, GPIO_GET_CHIPINFO_IOCTL, &info) &&
            !strcmp(info.label, "f100000.pinctrl") && info.lines > 58) {
            chip = candidate; break;
        }
        if (candidate >= 0) close(candidate);
    }
    globfree(&chips);
    if (chip < 0) { fputs("Verified TLMM GPIO chip missing\n", stderr); return EXIT_FAILURE; }
    struct gpio_v2_line_request request = {
        .offsets = {57, 58}, .num_lines = 2, .consumer = "odin-rear-paddles",
        .event_buffer_size = 64,
        .config = {
            // Preserve existing bias; never request output or write a GPIO.
            .flags = GPIO_V2_LINE_FLAG_INPUT | GPIO_V2_LINE_FLAG_ACTIVE_LOW |
                     GPIO_V2_LINE_FLAG_EDGE_RISING | GPIO_V2_LINE_FLAG_EDGE_FALLING,
            .num_attrs = 1,
            .attrs = {{.attr = {.id = GPIO_V2_LINE_ATTR_ID_DEBOUNCE,
                                .debounce_period_us = 20000}, .mask = 3}}
        }
    };
    if (ioctl(chip, GPIO_V2_GET_LINE_IOCTL, &request)) fail("GPIO input request");
    close(chip);
    int ui = open("/dev/uinput", O_WRONLY | O_CLOEXEC);
    if (ui < 0) fail("uinput open");
    if (ioctl(ui, UI_SET_EVBIT, EV_KEY) ||
        ioctl(ui, UI_SET_KEYBIT, BTN_TRIGGER_HAPPY1) ||
        ioctl(ui, UI_SET_KEYBIT, BTN_TRIGGER_HAPPY2)) fail("uinput keys");
    struct uinput_setup setup = {.id = {.bustype = BUS_VIRTUAL}, .name = "Odin Rear Paddles"};
    if (ioctl(ui, UI_DEV_SETUP, &setup) || ioctl(ui, UI_DEV_CREATE)) fail("uinput device");
    signal(SIGTERM, stop); signal(SIGINT, stop);
    sample(request.fd, ui);
    struct pollfd watch = {.fd = request.fd, .events = POLLIN};
    unsigned int sequence = 0;
    while (!stopped) {
        int ready = poll(&watch, 1, 500);
        if (ready < 0 && errno == EINTR) continue;
        if (ready < 0) fail("GPIO poll");
        if (watch.revents & (POLLERR | POLLHUP | POLLNVAL)) fail("GPIO disconnected");
        if (!(watch.revents & POLLIN)) continue;
        struct gpio_v2_line_event events[16];
        ssize_t size = read(request.fd, events, sizeof(events));
        if (size < 0 && errno == EINTR) continue;
        if (size <= 0 || size % sizeof(events[0])) fail("GPIO event read");
        for (size_t i = 0; i < (size_t)size / sizeof(events[0]); i++) {
            struct gpio_v2_line_event *event = &events[i];
            if (event->seqno != sequence + 1) {
                // Do not turn lost edges into phantom taps. Resynchronize all
                // evdev clients; they must wait for release before a gesture.
                emit(ui, EV_SYN, SYN_DROPPED, 0);
                sample(request.fd, ui);
                sequence = events[size / sizeof(events[0]) - 1].seqno;
                break;
            }
            sequence = event->seqno;
            if (event->offset != 57 && event->offset != 58) continue;
            emit(ui, EV_KEY, BTN_TRIGGER_HAPPY1 + event->offset - 57,
                 event->id == GPIO_V2_LINE_EVENT_RISING_EDGE);
            emit(ui, EV_SYN, SYN_REPORT, 0);
        }
    }
    emit(ui, EV_KEY, BTN_TRIGGER_HAPPY1, 0);
    emit(ui, EV_KEY, BTN_TRIGGER_HAPPY2, 0);
    emit(ui, EV_SYN, SYN_REPORT, 0);
    ioctl(ui, UI_DEV_DESTROY);
    close(ui); close(request.fd);
    return EXIT_SUCCESS;
}
