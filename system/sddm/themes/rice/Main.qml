import QtQuick
import QtQuick.Controls.Basic as C
import SddmComponents 2.0 as SDDM

Rectangle {
    id: root
    width: 1366
    height: 768
    color: config.bg

    SDDM.TextConstants { id: strings }
    readonly property real subject: Number(config.focusX) / 100
    readonly property real unit: Math.max(1, Math.min(width / 1550, height / 900))
    readonly property bool compact: height < 620
    readonly property bool narrow: width < 740
    readonly property int fieldHeight: compact ? 40 : Math.round(50 * unit)
    readonly property int corner: Math.min(20, Number(config.rounding)) * unit
    readonly property bool racing: config.profile === "racing"
    readonly property color muted: config.muted
    readonly property color accent: config.accent
    property date now: new Date()
    property string message: ""
    property bool busy: false
    property string confirmAction: ""

    function focusInput() {
        if (username.text.length)
            password.forceActiveFocus()
        else
            username.forceActiveFocus()
    }

    function login() {
        if (busy || session.currentIndex < 0)
            return
        if (!username.text.length) {
            username.forceActiveFocus()
            return
        }
        confirmAction = ""
        message = ""
        busy = true
        sddm.login(username.text, password.text, session.currentIndex)
        password.clear()
    }

    Component.onCompleted: focusInput()
    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            password.clear()
            root.message = strings.loginFailed
            root.focusInput()
        }
        function onLoginSucceeded() { root.message = strings.loginSucceeded }
        function onInformationMessage(message) { root.message = message }
    }
    Keys.onEscapePressed: {
        root.confirmAction = ""
        password.clear()
        root.focusInput()
    }
    Timer {
        running: true
        repeat: true
        interval: 1000
        onTriggered: root.now = new Date()
    }

    Item {
        id: scene
        x: panel.x === 0 ? panel.width : 0
        width: parent.width - panel.width
        height: parent.height
        clip: true

        Image {
            id: art
            source: config.customWallpaper === "1" ? "data/wallpaper" : "background.jpg"
            onStatusChanged: if (status === Image.Error && source !== Qt.resolvedUrl("background.jpg"))
                                 source = Qt.resolvedUrl("background.jpg")
            // Scale to cover, then center the subject as far as the crop allows.
            readonly property real ratio: implicitWidth / Math.max(1, implicitHeight)
            width: Math.max(scene.width, scene.height * ratio)
            height: Math.max(scene.height, scene.width / Math.max(0.01, ratio))
            x: Math.min(0, Math.max(scene.width - width, scene.width / 2 - root.subject * width))
            anchors.verticalCenter: parent.verticalCenter
            asynchronous: true
        }
    }

    component Label: Text {
        font.family: "Inter"
        font.pixelSize: 14 * root.unit
        color: config.fg
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    component FieldFrame: Rectangle {
        required property string icon
        color: config.surface
        radius: root.corner
        border.color: parent.activeFocus ? root.accent : Qt.alpha(root.muted, 0.3)
        border.width: parent.activeFocus ? 2 : 1
        Behavior on border.color { ColorAnimation { duration: 110 } }
        Glyph {
            anchors.left: parent.left
            anchors.leftMargin: 16 * root.unit
            anchors.verticalCenter: parent.verticalCenter
            width: 19 * root.unit
            height: width
            ink: parent.parent.activeFocus ? root.accent : root.muted
            symbol: parent.icon
        }
    }

    component Entry: C.TextField {
        width: parent.width
        height: root.fieldHeight
        leftPadding: 48 * root.unit
        rightPadding: 15 * root.unit
        font.family: "Inter"
        font.pixelSize: 15 * root.unit
        color: config.surfaceFg
        placeholderTextColor: root.muted
        selectionColor: config.button
        selectedTextColor: config.buttonFg
        verticalAlignment: TextInput.AlignVCenter
        readOnly: root.busy
        Accessible.name: placeholderText
        onTextEdited: root.message = ""
    }

    component QuietButton: C.Button {
        height: 34 * root.unit
        horizontalPadding: 9 * root.unit
        enabled: !root.busy
        contentItem: Label {
            text: parent.text
            color: parent.hovered || parent.activeFocus ? root.accent : root.muted
            font.pixelSize: 13 * root.unit
            font.weight: Font.Medium
            horizontalAlignment: Text.AlignHCenter
        }
        background: Rectangle {
            radius: root.corner
            color: parent.hovered || parent.down ? Qt.alpha(root.accent, 0.1) : "transparent"
            border.color: parent.visualFocus ? root.accent : "transparent"
        }
    }

    Rectangle {
        id: panel
        width: root.narrow ? root.width : Math.min(root.width * 0.5, Math.max(398, Math.min(root.width * 0.34, 526 * root.unit)))
        height: root.height
        x: root.subject < 0.5 ? root.width - width : 0
        color: root.color

        Item {
            id: inner
            anchors.centerIn: parent
            width: Math.min(parent.width - 40, 350 * root.unit, parent.width * 0.79)
            height: parent.height - (root.compact ? 24 : 80 * root.unit)

            Row {
                id: brand
                spacing: 12 * root.unit
                visible: inner.height >= form.height + footer.height + 52 * root.unit
                Emblem {
                    width: 38 * root.unit
                    height: 28 * root.unit
                    profile: config.profile
                    ink: root.racing && config.button === config.fg ? config.buttonFg : root.accent
                    highlight: root.racing ? config.fg : config.alternate
                }
                Label {
                    height: parent.height
                    width: inner.width - x - layout.width
                    text: config.title.toUpperCase()
                    font.pixelSize: 13 * root.unit
                    font.letterSpacing: 2.1 * root.unit
                    font.weight: Font.Bold
                    font.italic: root.racing
                }
            }

            QuietButton {
                id: layout
                anchors.right: parent.right
                visible: keyboard.layouts.length > 1
                width: visible ? 64 * root.unit : 0
                text: visible ? keyboard.layouts[keyboard.currentLayout].shortName.toUpperCase() : ""
                onClicked: keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length
            }

            Column {
                id: form
                width: parent.width
                anchors.verticalCenter: parent.verticalCenter
                spacing: root.compact ? 9 : 13 * root.unit

                Column {
                    width: parent.width
                    visible: inner.height > 360
                    spacing: 2 * root.unit
                    Label {
                        width: parent.width
                        text: Qt.formatTime(root.now, "HH:mm")
                        font.family: {
                            if (config.profile === "instrument") return "DejaVu Sans Mono"
                            if (["folio", "ink", "almanac"].includes(config.profile)) return "Noto Serif"
                            return "Inter"
                        }
                        font.pixelSize: root.compact ? 51 : 76 * root.unit
                        font.letterSpacing: -3 * root.unit
                        font.weight: root.racing ? Font.Black : config.profile === "gallery" ? Font.Bold : Font.Medium
                        font.italic: root.racing
                        fontSizeMode: Text.HorizontalFit
                    }
                    Label {
                        width: parent.width
                        text: Qt.formatDate(root.now, "dddd, d MMMM")
                        font.pixelSize: 16 * root.unit
                        color: root.muted
                    }
                    Item { width: 1; height: root.compact ? 4 : 18 * root.unit }
                }

                Entry {
                    id: username
                    text: userModel.lastUser
                    placeholderText: strings.userName
                    background: FieldFrame { icon: "user" }
                    onAccepted: password.forceActiveFocus()
                }
                Entry {
                    id: password
                    placeholderText: strings.password
                    echoMode: TextInput.Password
                    passwordMaskDelay: 0
                    inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                    background: FieldFrame { icon: "lock" }
                    onAccepted: root.login()
                }
                C.ComboBox {
                    id: session
                    width: parent.width
                    height: root.fieldHeight
                    enabled: !root.busy
                    model: sessionModel
                    textRole: "name"
                    currentIndex: count ? Math.max(0, Math.min(count - 1, sessionModel.lastIndex)) : -1
                    Accessible.name: strings.session
                    leftPadding: 48 * root.unit
                    rightPadding: 42 * root.unit
                    background: FieldFrame { icon: "screen" }
                    font.family: "Inter"
                    font.pixelSize: 15 * root.unit
                    delegate: C.ItemDelegate {
                        id: option
                        required property int index
                        required property string name
                        width: ListView.view.width
                        height: root.fieldHeight
                        highlighted: session.highlightedIndex === index
                        contentItem: Label {
                            text: option.name
                            leftPadding: 10 * root.unit
                            color: option.highlighted ? config.buttonFg : config.surfaceFg
                            font.weight: session.currentIndex === option.index ? Font.Bold : Font.Normal
                        }
                        background: Rectangle {
                            color: option.highlighted ? config.button : config.surface
                            radius: root.corner
                        }
                    }
                    popup: C.Popup {
                        y: session.height + 4
                        width: session.width
                        padding: 4
                        topMargin: 8
                        bottomMargin: 8
                        height: Math.min(root.height / 2, session.count * root.fieldHeight + padding * 2)
                        contentItem: ListView {
                            clip: true
                            model: session.delegateModel
                            currentIndex: session.highlightedIndex
                            highlightMoveDuration: 0
                            C.ScrollIndicator.vertical: C.ScrollIndicator {}
                        }
                        background: Rectangle {
                            color: config.surface
                            radius: root.corner + 2
                            border.color: root.muted
                        }
                    }
                    contentItem: Label {
                        color: config.surfaceFg
                        text: session.currentText
                        font: session.font
                    }
                    indicator: Glyph {
                        anchors.right: parent.right
                        anchors.rightMargin: 15 * root.unit
                        anchors.verticalCenter: parent.verticalCenter
                        width: 20 * root.unit
                        height: width
                        symbol: "down"
                        ink: root.muted
                    }
                }

                C.Button {
                    id: submit
                    width: parent.width
                    height: root.fieldHeight
                    enabled: !root.busy && session.currentIndex >= 0
                    text: root.busy ? qsTr("Signing in…") : qsTr("Sign in")
                    onClicked: root.login()
                    Keys.onReturnPressed: root.login()
                    background: Rectangle {
                        color: config.button
                        radius: root.corner
                        opacity: submit.down ? 0.75 : submit.hovered ? 0.92 : 1
                        Behavior on opacity { NumberAnimation { duration: 110 } }
                        border.color: submit.visualFocus ? config.fg : "transparent"
                        border.width: 2
                    }
                    contentItem: Label {
                        leftPadding: 14 * root.unit
                        text: submit.text
                        font.pixelSize: 16 * root.unit
                        font.weight: Font.DemiBold
                        color: config.buttonFg
                        Glyph {
                            anchors.right: parent.right
                            anchors.rightMargin: 12 * root.unit
                            anchors.verticalCenter: parent.verticalCenter
                            width: 22 * root.unit
                            height: width
                            symbol: "arrow"
                            ink: config.buttonFg
                        }
                    }
                }
                Label {
                    width: parent.width
                    height: 21 * root.unit
                    text: root.message || (!session.count ? qsTr("No sessions available")
                                                          : keyboard.capsLock ? strings.capslockWarning : "")
                    color: root.busy ? root.accent : config.danger
                }
            }

            Row {
                id: footer
                anchors.bottom: parent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 4 * root.unit
                Label {
                    visible: !(sddm.canSuspend || sddm.canReboot || sddm.canPowerOff)
                    color: root.muted
                    text: sddm.hostName
                }
                QuietButton {
                    visible: sddm.canSuspend
                    text: strings.suspend
                    onClicked: sddm.suspend()
                }
                QuietButton {
                    visible: sddm.canReboot
                    text: root.confirmAction === "restart" ? qsTr("Confirm reboot") : strings.reboot
                    onClicked: {
                        if (root.confirmAction === "restart") sddm.reboot()
                        root.confirmAction = "restart"
                        resetPower.restart()
                    }
                }
                QuietButton {
                    visible: sddm.canPowerOff
                    text: root.confirmAction === "off" ? qsTr("Confirm shutdown") : strings.shutdown
                    onClicked: {
                        if (root.confirmAction === "off") sddm.powerOff()
                        root.confirmAction = "off"
                        resetPower.restart()
                    }
                }
                Timer { id: resetPower; interval: 4000; onTriggered: root.confirmAction = "" }
            }
        }
    }
}
