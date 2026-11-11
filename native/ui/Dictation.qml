import QtQuick 6.11
import Quickshell
import Quickshell.Wayland
import qs.Commons as Theme
import qs.Ui as Ui
Item {
  id: root
  property alias backend: backend
  property alias window: window
  readonly property string phase: backend.meta.phase || "idle"
  readonly property bool recording: root.phase === "recording"
  readonly property bool busy: ["transcribing", "loading", "streaming"].indexOf(root.phase) >= 0
  readonly property bool shown: backend.opened && backend.connected && (recording || busy)
  Backend { id: backend; channel: "dictation" }
  PanelWindow {
    id: window
    visible: root.shown
    anchors.bottom: true
    margins.bottom: Theme.Style.space(32)
    implicitWidth: Theme.Style.space(360)
    implicitHeight: content.implicitHeight + Theme.Style.space(24)
    color: "transparent"
    WlrLayershell.namespace: "odin-dictation"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Normal
    exclusiveZone: 0
    Ui.BorderSurface {
      anchors.fill: parent
      radius: Theme.Style.cornerRadius
      color: Theme.Color.popups.background
      borderSpec: Theme.Border.surfaceSpec("popups", "border", Theme.Color.popups.border, Theme.Style.normalBorderWidth)
      Row {
        id: content
        anchors.centerIn: parent
        width: parent.width - Theme.Style.space(24)
        spacing: Theme.Style.spacing.sm
        Ui.OpticalGlyph {
          width: Theme.Style.space(24)
          height: details.height
          text: root.recording ? "󰍬" : "󰔟"
          fontFamily: Theme.Style.font.family
          fontSize: Theme.Style.font.iconLarge
          color: Theme.Color.accent
        }
        Column {
          id: details
          width: parent.width - Theme.Style.space(24) - cancel.implicitWidth - 2 * parent.spacing
          spacing: Theme.Style.spacing.xs
          Label {
            width: parent.width
            text: (root.recording ? "Dictating" : "Processing…") + " · " + (backend.meta.seconds || 0) + "s"
            font.pixelSize: Theme.Style.font.body
          }
          Item {
            id: meter
            width: parent.width
            height: Theme.Style.space(6)
            clip: true
            Rectangle { anchors.fill: parent; color: Theme.Style.normalFillFor(Theme.Color.popups.text, Theme.Color.accent) }
            Rectangle {
              id: fill
              height: parent.height
              color: Theme.Color.accent
              width: root.recording ? parent.width * Math.max(0, Math.min(1, ((backend.meta.peak_db ?? -120) + 60) / 60)) : parent.width * .25
              x: root.recording ? 0 : travel * (parent.width - width)
              property real travel: 0
              SequentialAnimation on travel {
                running: root.busy && root.shown
                loops: Animation.Infinite
                NumberAnimation { to: 1; duration: 750; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0; duration: 750; easing.type: Easing.InOutSine }
              }
            }
          }
          Label {
            width: parent.width
            text: root.recording ? (backend.meta.quiet ? "Input is very quiet" : "Press again to finish") : "Transcribing on this Portal"
            font.pixelSize: Theme.Style.font.caption
          }
        }
        Ui.Button {
          id: cancel
          text: "×"
          foreground: Theme.Color.popups.text
          bordered: true
          focusable: false
          onClicked: backend.send("cancel")
        }
      }
    }
  }
}
