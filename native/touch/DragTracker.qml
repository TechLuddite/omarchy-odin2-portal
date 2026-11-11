// Desktop subset of moarchy.common/DragTracker.qml, Simon Schubert, MIT.
// Source revision and local changes: upstream.json. See LICENSE.
// Sheets, progress, fling speed and axis latching are unnecessary here:
// desktop actions commit once on release, using the final dominant axis.
import QtQuick

Item {
  id: drag
  visible: false
  width: 0
  height: 0
  property bool active: false
  property real startX: 0
  property real startY: 0
  property real dx: 0
  property real dy: 0
  property int watchdogMs: 3000
  signal finished(real deltaX, real deltaY)

  // Scene coordinates keep the origin independent of the input item's size.
  function press(sceneX: real, sceneY: real): void {
    drag.startX = sceneX
    drag.startY = sceneY
    drag.dx = 0
    drag.dy = 0
    drag.active = true
    watchdog.restart()
  }
  function move(sceneX: real, sceneY: real): void {
    if (!drag.active) return
    drag.dx = sceneX - drag.startX
    drag.dy = sceneY - drag.startY
    watchdog.restart()
  }
  function release(): void {
    if (!drag.active) return
    var x = drag.dx, y = drag.dy
    drag.cancel()
    drag.finished(x, y)
  }
  function cancel(): void {
    watchdog.stop()
    drag.active = false
    drag.dx = 0
    drag.dy = 0
  }
  Timer { id: watchdog; interval: drag.watchdogMs; onTriggered: drag.cancel() }
}
