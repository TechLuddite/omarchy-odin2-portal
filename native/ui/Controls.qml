import QtQuick 6.11
import qs.Commons as Theme
import qs.Ui as Ui
Surface {
  id: root
  property alias backend: backend
  readonly property var names: ({game: "Game Mode", os: "OS Mode"})
  readonly property var next: ({game: "os", os: "game"})
  shown: backend.opened
  rightAligned: true
  namespace: "odin-control-panel"
  preferredWidth: Theme.Style.space(500)
  Backend { id: backend; channel: "controls" }
  Row {
    width: parent.width
    Label { width: parent.width - close.implicitWidth; text: "Odin Controls"; font.pixelSize: Theme.Style.font.title }
    Ui.Button { id: close; text: "Close"; foreground: Theme.Color.popups.text; bordered: true; focusable: true; onClicked: backend.close() }
  }
  Ui.PanelSeparator { foreground: Theme.Color.popups.text }
  Label { width: parent.width; text: backend.field("status", "label", "Connecting…") }
  Ui.Button {
    width: parent.width
    height: Math.max(implicitHeight, Theme.Style.space(48))
    bordered: true
    foreground: Theme.Color.popups.text
    focusable: true
    text: root.names[backend.meta.mode || "game"] + " → " + root.names[root.next[backend.meta.mode || "game"]]
    onClicked: backend.send("gamepad-mode-toggle")
  }
  Grid {
    width: parent.width
    columns: Math.max(1, Math.min(3, Math.floor(width / Theme.Style.space(125))))
    spacing: Theme.Style.spacing.sm
    Repeater {
      model: [ ["Terminal", "terminal"], ["Browser", "browser"], ["Files", "files"],
        ["Keyboard", "keyboard-show"], ["Omavoice", "voice-toggle"],
        ["Dictation", "dictation-toggle"],
        ["Previous space", "workspace-previous"], ["Next space", "workspace-next"],
        ["Right-click", "right-click"] ]
      Ui.Button {
        required property var modelData
        width: (parent.width - parent.spacing * (parent.columns - 1)) / parent.columns
        height: Math.max(implicitHeight, Theme.Style.space(48))
        bordered: true
        focusable: true
        foreground: Theme.Color.popups.text
        fontSize: Theme.Style.font.bodySmall
        text: modelData[0]
        onClicked: backend.send(modelData[1])
      }
    }
  }
  Ui.PanelSectionHeader { text: "CONTROLLER GUIDE"; foreground: Theme.Color.popups.text }
  Label {
    width: parent.width
    font.pixelSize: Theme.Style.font.bodySmall
    text: "Hold left rear paddle, tap right: Game ↔ OS\n"
      + "Left rear paddle (OS Mode): toggle Omavoice\n"
      + "Right rear paddle (OS Mode): toggle dictation\n"
      + "Back button (Game Mode): toggle on-screen keyboard\n"
      + "OS Mode combines saved mappings and pointer controls.\n"
      + "Left stick: pointer · right stick: scroll\n"
      + "A: left-click/drag · B: right-click · L2: Esc · R2: Enter\n"
      + "L1/R1: previous/next desktop\n"
      + "Saved Gamepad Mapping bindings override pointer defaults."
  }
}
