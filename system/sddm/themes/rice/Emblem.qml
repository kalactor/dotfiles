import QtQuick

// Draw at the greeter's scale without relying on the user's icon fonts.
Canvas {
    id: mark
    required property string profile
    required property color ink
    required property color highlight
    onPaint: {
        const ctx = getContext("2d")
        ctx.reset()
        ctx.scale(width / 44, height / 32)
        ctx.fillStyle = ink
        ctx.strokeStyle = highlight
        ctx.lineWidth = 1.8

        function disc(x, y, r) {
            ctx.beginPath()
            ctx.arc(x, y, r, 0, 2 * Math.PI)
            ctx.fill()
        }

        switch (profile) {
        case "receiver":
            for (let j = 0; j < 11; j++)
                ctx.fillRect(2 + 4*j, 7, 1.5, j % 2 === 0 ? 11 : 6)
            ctx.fillStyle = highlight
            ctx.fillRect(25, 4, 3, 21)
            break
        case "racing":
            ctx.transform(1, 0, -0.55, 1, 15, 0)
            ctx.fillRect(0, 5, 13, 22)
            ctx.fillRect(16, 5, 8, 22)
            ctx.fillStyle = highlight
            ctx.fillRect(27, 5, 5, 22)
            break
        case "perilune":
            disc(22, 16, 12)
            ctx.translate(22, 16)
            ctx.rotate(-0.52)
            ctx.beginPath()
            ctx.ellipse(-23, -6, 46, 12)
            ctx.stroke()
            ctx.fillStyle = highlight
            disc(-20, 3, 2.6)
            break
        case "instrument":
            ctx.fillRect(1, 4, 4, 24)
            ctx.fillRect(9, 4, 4, 24)
            ctx.fillStyle = highlight
            ctx.fillRect(18, 24, 22, 4)
            break
        case "folio":
            ctx.fillRect(1, 4, 6, 24)
            ctx.fillRect(10, 4, 3, 24)
            ctx.rotate(-0.29)
            ctx.fillStyle = highlight
            ctx.fillRect(15, 10, 10, 24)
            break
        case "gallery":
            ctx.fillRect(0, 6, 20, 20)
            ctx.fillStyle = highlight
            disc(31, 16, 10)
            break
        case "ink":
            disc(19, 16, 14)
            ctx.clearRect(0, 21, 44, 2)
            ctx.clearRect(0, 26, 44, 2)
            break
        default:
            disc(26, 12, 9)
            ctx.beginPath()
            ctx.moveTo(0, 27)
            ctx.lineTo(13, 12)
            ctx.lineTo(24, 25)
            ctx.lineTo(31, 18)
            ctx.lineTo(41, 27)
            ctx.stroke()
        }
    }
}
