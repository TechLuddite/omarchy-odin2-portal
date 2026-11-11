"""Logical work-area bounds shared by the controls panel and layout checks."""
def panel_bounds(monitors, connector=None, fallback=(500, 720)):
    monitor = next((m for m in monitors if m.get('name') == connector), None)
    monitor = monitor or next((m for m in monitors if m.get('focused')), None)
    if monitor:
        width, height = monitor['width'], monitor['height']
        if monitor.get('transform', 0) % 2:
            width, height = height, width
        scale = monitor.get('scale', 1)
        width, height = width / scale, height / scale
        left, top, right, bottom = monitor.get('reserved', [0, 0, 0, 0])
        width -= left + right
        height -= top + bottom
    else:
        width, height = fallback
    return max(1, min(500, int(width) - 24)), max(1, int(height) - 24)
