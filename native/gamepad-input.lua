-- The physical pad has BTN_BACK and is classified as a libinput mouse.
-- Do not send its raw pointer navigation to desktop apps behind the mapper.
-- Games and our brokers continue reading evdev; virtual pointers stay enabled.
-- Separate volume/power devices are unaffected.
hl.device({ name = "ayn-odin2-gamepad", enabled = false })
