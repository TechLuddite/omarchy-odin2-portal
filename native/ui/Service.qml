import QtQuick 6.11
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons as Theme
import qs.Ui as Ui
Item {
  id: root
  property real availableWidth: Quickshell.screens[0]?.width || 720
  property real availableHeight: Quickshell.screens[0]?.height || 720
  property string toastMode: "game"
  property bool toastVisible: false
  readonly property var labels: ({game: "Game Mode", os: "OS Mode"})
  readonly property var descriptions: ({game: "Gamepad passes through to games", os: "Mouse + keyboard"})
  readonly property var panels: ({controls: controls, voice: voice, microphone: microphone,
    "microphone-alsa": alsa, "microphone-processed": processed})
  function open(channel) {
    var panel = panels[channel]
    if (!panel) return "unknown view"
    panel.backend.opened = true
    return "ok"
  }
  Controls { id: controls; availableWidth: root.availableWidth; availableHeight: root.availableHeight }
  Diagnostic { id: voice; channel: "voice"; availableWidth: root.availableWidth; availableHeight: root.availableHeight }
  Diagnostic { id: microphone; channel: "microphone"; availableWidth: root.availableWidth; availableHeight: root.availableHeight }
  Diagnostic { id: alsa; channel: "microphone-alsa"; availableWidth: root.availableWidth; availableHeight: root.availableHeight }
  Diagnostic { id: processed; channel: "microphone-processed"; availableWidth: root.availableWidth; availableHeight: root.availableHeight }
  // Compact dictation now belongs to the published Luddite Voice OSD plugin.
  // The agent status overlay and composer live in the separate Bugs plugin.
  Timer {
    interval: 750
    repeat: true
    running: controls.shown || voice.shown || microphone.shown || alsa.shown || processed.shown
    triggeredOnStart: true
    onTriggered: if (!monitors.running) monitors.running = true
  }
  Process {
    id: monitors
    command: ["hyprctl", "-j", "monitors"]
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var all = JSON.parse(text)
          var m = all.find(x => x.focused) || all[0]
          var w = m.width, h = m.height
          if (m.transform % 2) { var tmp = w; w = h; h = tmp }
          root.availableWidth = w / m.scale - m.reserved[0] - m.reserved[2]
          root.availableHeight = h / m.scale - m.reserved[1] - m.reserved[3]
        } catch (e) {}
      }
    }
  }
  Timer { id: toastTimer; interval: 1800; onTriggered: root.toastVisible = false }
  PanelWindow {
    visible: root.toastVisible
    anchors.top: true
    margins.top: Theme.Style.space(64)
    implicitWidth: Math.min(Theme.Style.space(480), Math.max(toastTitle.implicitWidth, toastDetail.implicitWidth) + Theme.Style.spacing.popupPadding * 2 + 4)
    implicitHeight: toastColumn.implicitHeight + Theme.Style.spacing.popupPadding * 2 + 4
    color: "transparent"
    WlrLayershell.namespace: "odin-mode-toast"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    mask: Region {}
    Ui.BorderSurface {
      anchors.fill: parent
      radius: Theme.Style.cornerRadius
      color: Theme.Color.popups.background
      borderSpec: Theme.Border.surfaceSpec("popups", "border", Theme.Color.popups.border, Theme.Style.normalBorderWidth)
      Column {
        id: toastColumn
        anchors.centerIn: parent
        spacing: Theme.Style.spacing.sm
        Label { id: toastTitle; anchors.horizontalCenter: parent.horizontalCenter; text: root.labels[root.toastMode]; font.pixelSize: Theme.Style.font.title }
        Label { id: toastDetail; anchors.horizontalCenter: parent.horizontalCenter; text: root.descriptions[root.toastMode] }
      }
    }
  }
  IpcHandler {
    target: "odin-native"
    function open(channel: string): string { return root.open(channel) }
    function close(channel: string): string {
      var panel = root.panels[channel]
      if (!panel) return "unknown view"
      panel.backend.close()
      return "ok"
    }
    function modeToast(mode: string): string {
      if (root.labels[mode] === undefined) return "unknown mode"
      root.toastMode = mode
      root.toastVisible = true
      toastTimer.restart()
      return "ok"
    }
    function dictationStatus(): string {
      return JSON.stringify({connected: false, shown: false, migrated: "luddite-voice-osd"})
    }
    function status(): string {
      var views = []
      var sizes = {}
      for (var name in root.panels) if (root.panels[name].shown) views.push(name)
      for (var view of views) if (root.panels[view].window)
        sizes[view] = {width: root.panels[view].window.width, height: root.panels[view].window.height}
      return JSON.stringify({views: views, sizes: sizes,
        foreground: String(Theme.Color.popups.text), background: String(Theme.Color.popups.background),
        accent: String(Theme.Color.accent), radius: Theme.Style.cornerRadius, font: Theme.Style.font.family,
        normalBorder: Theme.Style.normalBorderWidth, hoverBorder: Theme.Style.hoverBorderWidth,
        width: root.availableWidth, height: root.availableHeight})
    }
  }
}
