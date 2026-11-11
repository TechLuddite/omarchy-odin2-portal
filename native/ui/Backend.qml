import QtQuick 6.11
import Quickshell
import Quickshell.Io
Item {
  id: root
  property string channel: ""
  property bool opened: false
  property var snapshot: ({widgets: {}, meta: {}})
  readonly property var widgets: snapshot.widgets || ({})
  readonly property var meta: snapshot.meta || ({})
  readonly property bool connected: socket.connected
  function field(name, key, fallback) {
    var widget = widgets[name]
    return widget && widget[key] !== undefined ? widget[key] : fallback
  }
  function send(action) {
    if (socket.connected) { socket.write(JSON.stringify({action: action}) + "\n"); socket.flush() }
  }
  function close() { send("close"); opened = false }
  Socket {
    id: socket
    path: Quickshell.env("XDG_RUNTIME_DIR") + "/odin-native-ui/" + root.channel + ".sock"
    connected: root.opened
    property bool wasConnected: false
    onConnectionStateChanged: {
      if (connected) wasConnected = true
      else if (wasConnected) { root.opened = false; wasConnected = false }
    }
    // Closing from the error signal re-enters Quickshell's socket cleanup.
    // Let that callback finish before changing the connection binding.
    onError: Qt.callLater(function() { root.opened = false })
    parser: SplitParser {
      onRead: data => {
        try { root.snapshot = JSON.parse(data) } catch (error) { root.close() }
      }
    }
  }
  Timer {
    interval: 250
    repeat: true
    running: root.opened && socket.connected
    onTriggered: root.send("ready")
  }
}
