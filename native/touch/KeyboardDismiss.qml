// Stock-desktop OSK dismissal, following Simon Schubert's mobile convention.
// This input affordance is independent of the retired mobile presentation.
import QtQuick 6.11
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons as Theme
Item {
  id: root
  property var keyboard: ({visible: false})
  property bool observerReady: false
  property bool tracking: false
  property real startX: 0
  property real startY: 0
  property real dx: 0
  property real dy: 0
  function reset() { watchdog.stop(); tracking = false; dx = 0; dy = 0 }
  function beginGesture(x, y) {
    startX = x; startY = y; dx = 0; dy = 0; tracking = true; watchdog.restart()
  }
  function moveGesture(x, y) {
    if (!tracking) return
    dx = x - startX; dy = y - startY; watchdog.restart()
  }
  function endGesture() {
    var dismiss = tracking && dx >= Theme.Style.space(48) && dx > Math.abs(dy)
    reset()
    if (dismiss) Quickshell.execDetached([Quickshell.env("HOME") + "/.local/bin/odin-stock-keyboard", "hide"])
  }
  Process {
    running: true
    command: [Quickshell.env("HOME") + "/.local/bin/odin-osk-state"]
    stdout: SplitParser {
      onRead: data => {
        try { root.keyboard = JSON.parse(data); root.observerReady = true }
        catch (e) { root.keyboard = {visible: false}; root.observerReady = false }
        if (!root.keyboard.visible) root.reset()
      }
    }
    onExited: { root.observerReady = false; root.keyboard = {visible: false}; root.reset() }
  }
  Timer { id: watchdog; interval: 3000; onTriggered: root.reset() }
  PanelWindow {
    id: edge
    visible: root.keyboard.visible
    screen: Quickshell.screens.find(s => s.name === root.keyboard.output) || Quickshell.screens[0]
    // The surface is only the edge handle. A full-screen surface with a small
    // input mask made desktop right-click hooks (Orb) see a covering layer.
    // Touch and pointer motion stay with this surface after press, so the
    // swipe is still tracked beyond its bounds.
    anchors { top: true; left: true }
    margins.top: Math.max(0, (root.keyboard.y || 0) - (edge.screen?.y || 0) - Theme.Style.space(24))
    implicitWidth: Theme.Style.space(16)
    implicitHeight: Theme.Style.space(48)
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "odin-desktop-keyboard-dismiss"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    MouseArea {
      anchors.fill: parent
      onPressed: mouse => root.beginGesture(mouse.x, mouse.y)
      onPositionChanged: mouse => root.moveGesture(mouse.x, mouse.y)
      onReleased: root.endGesture()
      onCanceled: root.reset()
    }
  }
}
