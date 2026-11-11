import QtQuick 6.11
import qs.Commons as Theme
import qs.Ui as Ui
Surface {
  id: root
  property string channel: "voice"
  property alias backend: backend
  readonly property bool voice: channel === "voice"
  shown: backend.opened
  namespace: voice ? "odin-voice" : "odin-microphone-check"
  Backend { id: backend; channel: root.channel }
  Row {
    width: parent.width
    Label { width: parent.width - close.implicitWidth; text: backend.snapshot.title || "Connecting…"; font.pixelSize: Theme.Style.font.title }
    Ui.Button { id: close; text: "Close"; foreground: Theme.Color.popups.text; bordered: true; focusable: true; onClicked: backend.close() }
  }
  Ui.PanelSeparator { foreground: Theme.Color.popups.text }
  Label {
    width: parent.width
    text: backend.field("status", "label", "Microphone off — connecting…")
    color: backend.field("status", "error", false) ? Theme.Color.urgent : Theme.Color.popups.text
    font.pixelSize: Theme.Style.font.subtitle
  }
  Label {
    width: parent.width
    text: root.voice ? "Stops after 12 seconds. Speech stays on this Portal.\nDictation inserts words into the focused app."
                     : "Tap Start, then speak while Recording is shown. Stops after 20 seconds.\nInput: " + (backend.meta.input || "")
  }
  Ui.BorderSurface {
    width: parent.width
    height: Theme.Style.space(8)
    radius: Theme.Style.cornerRadius
    color: Theme.Style.normalFillFor(Theme.Color.popups.text, Theme.Color.accent)
    borderSpec: Theme.Border.controlSpec("normal", Theme.Color.popups.text, Theme.Color.accent)
    Ui.BorderSurface {
      width: parent.width * backend.field("meter", "fraction", 0)
      height: parent.height
      radius: Theme.Style.cornerRadius
      color: Theme.Color.accent
    }
  }
  Label { width: parent.width; text: backend.field("meter", "text", "Input level") + " " + backend.field("level", "label", ""); font.pixelSize: Theme.Style.font.caption }
  Row {
    visible: root.voice
    spacing: Theme.Style.spacing.sm
    Repeater {
      model: [["Commands", "commands"], ["Dictation", "dictation"]]
      Ui.Button {
        required property var modelData
        text: modelData[0]
        selected: backend.meta.mode === modelData[1]
        enabled: backend.meta.busy !== true
        bordered: true
        focusable: true
        foreground: Theme.Color.popups.text
        onClicked: backend.send(modelData[1])
      }
    }
  }
  Flow {
    width: parent.width
    spacing: Theme.Style.spacing.sm
    Repeater {
      model: root.voice ? [["listen", "Listen"], ["stop", "Stop"]] : [["start", "Start recording"], ["stop", "Stop and transcribe"], ["play", "Play recording"]]
      Ui.Button {
        required property var modelData
        text: backend.field(modelData[0], "label", modelData[1])
        enabled: backend.field(modelData[0], "sensitive", false)
        opacity: enabled ? 1 : 0.45
        bordered: true
        focusable: true
        foreground: Theme.Color.popups.text
        height: Math.max(implicitHeight, Theme.Style.space(48))
        onClicked: backend.send(modelData[0])
      }
    }
  }
  Label { width: parent.width; text: backend.field("play_status", "label", ""); visible: text !== "" }
  Label { width: parent.width; text: backend.field("result", root.voice ? "label" : "text", ""); font.pixelSize: Theme.Style.font.bodySmall }
  Label { width: parent.width; text: backend.field("saved", "label", ""); visible: text !== ""; font.pixelSize: Theme.Style.font.caption }
}
