import QtQuick

Canvas {
    required property string symbol
    required property color ink
    onInkChanged: requestPaint()
    onPaint: {
        const c = getContext("2d")
        c.reset()
        c.scale(width / 24, height / 24)
        c.strokeStyle = ink
        c.lineWidth = 1.75
        c.lineCap = "round"
        c.lineJoin = "round"
        c.beginPath()
        switch (symbol) {
        case "user":
            c.arc(12, 8, 4, 0, 2 * Math.PI)
            c.moveTo(4, 21)
            c.bezierCurveTo(4, 12, 20, 12, 20, 21)
            break
        case "lock":
            c.roundedRect(5, 10, 14, 11, 2, 2)
            c.moveTo(8, 10)
            c.lineTo(8, 7)
            c.arc(12, 7, 4, Math.PI, Math.PI * 2)
            c.lineTo(16, 10)
            c.moveTo(12, 14)
            c.lineTo(12, 17)
            break
        case "screen":
            c.roundedRect(2, 4, 20, 13, 2, 2)
            c.moveTo(12, 17)
            c.lineTo(12, 21)
            c.moveTo(8, 21)
            c.lineTo(16, 21)
            break
        case "down":
            c.moveTo(7, 10)
            c.lineTo(12, 15)
            c.lineTo(17, 10)
            break
        case "arrow":
            c.moveTo(3, 12)
            c.lineTo(20, 12)
            c.moveTo(14, 6)
            c.lineTo(20, 12)
            c.lineTo(14, 18)
            break
        }
        c.stroke()
    }
}
