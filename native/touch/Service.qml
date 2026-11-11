// Stock-desktop adaptation of Simon Schubert's moarchy.gestures (MIT).
// The edge-surface / implicit-touch-grab model and directional commit rule
// come from that plugin. Source revision and changes are in upstream.json.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons as Theme

Item {
  id: root
  readonly property int edgeHeight: Theme.Style.space(8)
  readonly property real commitDistance: Theme.Style.space(56)
  readonly property bool bottomVisible: strip.visible

  // Migrated from Odin Interfaces; this remains the only OSK observer/owner.
  KeyboardDismiss { id: keyboardDismiss }

  function actionFor(dx: real, dy: real): string {
    // Simon's convention: horizontal wins ties; left moves to next workspace.
    if (Math.abs(dx) >= Math.abs(dy)) {
      if (dx <= -root.commitDistance) return "next"
      if (dx >= root.commitDistance) return "previous"
    } else if (dy <= -root.commitDistance) return "menu"
    return ""
  }
  function commandFor(action: string): var {
    if (action === "menu") return ["omarchy-shell", "shell", "summon", "omarchy.menu", '{"menu":"root"}']
    if (action === "next" || action === "previous")
      return ["hyprctl", "dispatch", 'hl.dsp.focus({ workspace = "e' + (action === "next" ? "+1" : "-1") + '" })']
    return []
  }
  DragTracker {
    id: bottomDrag
    onFinished: (dx, dy) => {
      var command = root.commandFor(root.actionFor(dx, dy))
      if (command.length) Quickshell.execDetached(command)
    }
  }
  PanelWindow {
    id: strip
    // Keep the keyboard's entire key area available while it is showing.
    visible: keyboardDismiss.observerReady && !keyboardDismiss.keyboard.visible
    screen: Quickshell.screens[0]
    anchors { bottom: true; left: true; right: true }
    implicitHeight: root.edgeHeight
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "odin-desktop-touch-bottom"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    onVisibleChanged: if (!visible) bottomDrag.cancel()
    MultiPointTouchArea {
      anchors.fill: parent
      maximumTouchPoints: 1
      mouseEnabled: false
      onPressed: pts => { if (pts.length) bottomDrag.press(pts[0].sceneX, pts[0].sceneY) }
      onUpdated: pts => { if (pts.length) bottomDrag.move(pts[0].sceneX, pts[0].sceneY) }
      onReleased: pts => {
        if (pts.length) bottomDrag.move(pts[0].sceneX, pts[0].sceneY)
        bottomDrag.release()
      }
      onCanceled: bottomDrag.cancel()
    }
  }
  IpcHandler {
    target: "odin-touch"
    // Read-only diagnostics: no synthetic desktop input or command IPC.
    function status(): string {
      return JSON.stringify({bottomVisible: strip.visible, observerReady: keyboardDismiss.observerReady, edgeHeight: root.edgeHeight,
        tracking: bottomDrag.active, keyboardVisible: !!keyboardDismiss.keyboard.visible,
        keyboardTracking: keyboardDismiss.tracking, screen: strip.screen?.name || ""})
    }
  }
}
