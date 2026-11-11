import QtQuick 6.11
import QtQuick.Controls as QQC
import Quickshell
import Quickshell.Wayland
import qs.Commons as Theme
import qs.Ui as Ui
Item {
  id: root
  property bool shown: false
  property string namespace: "odin-native-panel"
  property bool rightAligned: false
  property real availableWidth: 720
  property real availableHeight: 720
  property int preferredWidth: Theme.Style.space(600)
  property alias content: column
  default property alias contents: column.data
  property alias window: panel
  signal dismissed()
  readonly property int pad: Theme.Style.spacing.popupPadding
  PanelWindow {
    id: panel
    visible: root.shown
    anchors.top: true
    anchors.right: root.rightAligned
    margins.top: Theme.Style.space(12)
    margins.right: Theme.Style.space(12)
    implicitWidth: Math.max(1, Math.min(root.preferredWidth, root.availableWidth - Theme.Style.space(24)))
    implicitHeight: Math.max(1, Math.min(column.implicitHeight + 2 * root.pad + card.borderTop + card.borderBottom,
                                        root.availableHeight - Theme.Style.space(24)))
    color: "transparent"
    WlrLayershell.namespace: root.namespace
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Normal
    exclusiveZone: 0
    Ui.BorderSurface {
      id: card
      anchors.fill: parent
      radius: Theme.Style.cornerRadius
      color: Theme.Color.popups.background
      borderSpec: Theme.Border.surfaceSpec("popups", "border", Theme.Color.popups.border, Theme.Style.normalBorderWidth)
      Flickable {
        id: scroll
        anchors.fill: parent
        anchors.leftMargin: root.pad + card.borderLeft
        anchors.rightMargin: root.pad + card.borderRight
        anchors.topMargin: root.pad + card.borderTop
        anchors.bottomMargin: root.pad + card.borderBottom
        contentWidth: width
        contentHeight: column.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: contentHeight > height
        QQC.ScrollBar.vertical: QQC.ScrollBar {
          contentItem: Ui.BorderSurface {
            implicitWidth: Theme.Style.space(4)
            implicitHeight: Theme.Style.space(24)
            color: Theme.Color.muted
            radius: Theme.Style.cornerRadius
          }
          background: Item {}
        }
        Column {
          id: column
          width: scroll.width
          spacing: Theme.Style.spacing.md
        }
      }
    }
  }
}
