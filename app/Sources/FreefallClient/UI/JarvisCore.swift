import SwiftUI

public final class JarvisPalette: ObservableObject {
    public static let shared = JarvisPalette()
    @Published public var red = false
}

/// One dial for the pointer, the command panel and the application mark.
/// Stroke widths scale independently at small sizes to preserve legibility.
public struct JarvisCore: View {
    @ObservedObject private var mode=JarvisPalette.shared
    public var state: BuddyState
    public var time: Double
    public var level: Double
    public init(state: BuddyState = .idle, time: Double = 0, level: Double = 0) {
        self.state = state
        self.time = time
        self.level = level
    }

    public var body: some View {
        let movement = Theme.Motion.reduce ? 0 : time
        let red = mode.red
        Canvas { ctx, size in
            let d = min(size.width, size.height)
            let fine = d > 46
            let pulse = min(1, max(0, level))
            let angle = movement * (state == .thinking ? 142 : state == .working ? 90 : 9)
            let bright: Color
            let base: Color
            switch state {
            case .paused, .waiting: bright = Color(nsColor: NSColor(hex: 0xFFE694)); base = .orange
            case .error: bright = Color(nsColor: NSColor(hex: 0xFFB2B9)); base = Color(nsColor: NSColor(hex: 0xFF365C))
            case .done: bright = Color(nsColor: NSColor(hex: 0xABFFE4)); base = .mint
            default: bright = Color(nsColor: NSColor(hex: red ? 0xFF9181 : 0x82F3FF)); base = Color(nsColor: NSColor(hex: red ? 0xFF152E : 0x188CFF))
            }
            let void = Color(nsColor: NSColor(hex: red ? 0x21030A : 0x030D1F))
            ctx.translateBy(x: size.width/2, y: size.height/2)
            ctx.scaleBy(x: d/100, y: d/100)
            func disc(_ r: CGFloat) -> Path { Path(ellipseIn: CGRect(x: -r, y: -r, width: r*2, height: r*2)) }
            func arc(_ r: CGFloat, _ start: Double, _ span: Double, _ width: CGFloat, _ color: Color) {
                var p = Path()
                p.addArc(center: .zero, radius: r, startAngle: .degrees(start), endAngle: .degrees(start+span), clockwise: false)
                ctx.stroke(p, with: .color(color), lineWidth: width)
            }
            func glow(_ r: CGFloat, _ c: Color) {
                ctx.fill(disc(r), with: .radialGradient(Gradient(colors: [c, c.opacity(0)]), center: .zero, startRadius: 0, endRadius: r))
            }
            ctx.fill(disc(49), with: .color(void))
            ctx.stroke(disc(48.3), with: .color(bright.opacity(fine ? 0.38 : 0.94)), lineWidth: fine ? 0.75 : 2.5)
            ctx.fill(disc(46), with: .radialGradient(Gradient(colors: [base.opacity(0.5), void, base.opacity(0.3), void]), center: .zero, startRadius: 0, endRadius: 47))
            if fine {
                var ticks = Path()
                for i in 0..<96 {
                    let theta = Double(i) * Double.pi / 48
                    let delta = i % 4 == 0 ? 4.3 : 1.9
                    ticks.move(to: CGPoint(x: cos(theta)*46.1, y: sin(theta)*46.1))
                    ticks.addLine(to: CGPoint(x: cos(theta)*(46.1-delta), y: sin(theta)*(46.1-delta)))
                }
                ctx.stroke(ticks, with: .color(bright.opacity(0.82)), lineWidth: 0.74)
                for i in 0..<4 {
                    let a = Double(i)*90
                    arc(48.4, a-8, 16, 1.8, bright)
                    arc(33.5, a-angle*1.35, 54, 1.1, base)
                    arc(33.5, a-angle*1.35+59, 5, 1.4, .white)
                }
                for i in 0..<24 {
                    arc(28.5, Double(i)*15+angle*0.4, 12, 2.6, base.opacity(i%4 == 0 ? 0.95 : 0.47))
                }
            }
            for i in 0..<3 {
                let a = Double(i)*120 - 84 + angle
                let r: CGFloat = fine ? 39 : 39.5
                arc(r, a, 88, fine ? 3.7 : 8, base)
                arc(r, a, 32, fine ? 3.7 : 8, bright)
                arc(r, a+94, 9, fine ? 3.7 : 8, bright.opacity(0.85))
            }
            let lens: CGFloat = fine ? 24.5 : 28
            ctx.fill(disc(lens), with: .color(void))
            glow(lens, base.opacity(0.68 + 0.25 * pulse))
            ctx.stroke(disc(lens), with: .color(bright.opacity(fine ? 0.95 : 0.62)), lineWidth: fine ? 1 : 2.6)
            var glyph = Path()
            let line: CGFloat = fine ? 3.7 : 6.4
            switch state {
            case .listening:
                for i in -2...2 {
                    let h = 3.0 + (2 - Double(abs(i))) * 2.9 + pulse * (6 + 5 * sin(movement * 13 + Double(i)*1.7))
                    glyph.move(to: CGPoint(x: Double(i)*7.8, y: -h))
                    glyph.addLine(to: CGPoint(x: Double(i)*7.8, y: h))
                }
            case .waiting, .paused:
                for x in [-6.0,6.0] {
                    glyph.move(to: CGPoint(x: x,y: -10)); glyph.addLine(to: CGPoint(x: x,y: 10))
                }
            case .error:
                glyph.move(to: CGPoint(x:0,y:-13)); glyph.addLine(to: CGPoint(x:0,y:4))
                glyph.move(to: CGPoint(x:0,y:13)); glyph.addLine(to: CGPoint(x:0,y:13.5))
            case .done:
                glyph.move(to: CGPoint(x:-13,y:0)); glyph.addLine(to: CGPoint(x:-4,y:9)); glyph.addLine(to: CGPoint(x:14,y:-10))
            case .thinking:
                for i in -1...1 {
                    let y = sin(movement*7 + Double(i)*1.7)*4
                    glyph.move(to: CGPoint(x:Double(i)*10,y:y)); glyph.addLine(to: CGPoint(x:Double(i)*10,y:y+0.4))
                }
            default:
                if red {
                    for j in 0..<3 {
                        let tr = CGAffineTransform(rotationAngle: Double(j)*Double.pi*2/3)
                        glyph.move(to: CGPoint(x:-10,y:-8).applying(tr))
                        glyph.addLine(to: CGPoint(x:0,y:-15).applying(tr))
                        glyph.addLine(to: CGPoint(x:10,y:-8).applying(tr))
                    }
                    break
                }
                // A squared cap and cut corner echo the Jarvis dashboard lettering.
                glyph.move(to: CGPoint(x:-5,y:-12)); glyph.addLine(to: CGPoint(x:10,y:-12))
                glyph.addLine(to: CGPoint(x:10,y:6)); glyph.addLine(to: CGPoint(x:3,y:13))
                glyph.addLine(to: CGPoint(x:-7,y:13)); glyph.addLine(to: CGPoint(x:-12,y:8))
            }
            if fine {
                ctx.drawLayer { c in
                    c.addFilter(.blur(radius: d * 0.035))
                    c.stroke(glyph, with: .color(bright), style: StrokeStyle(lineWidth: line*1.8, lineCap: .round, lineJoin: .round))
                }
            }
            ctx.stroke(glyph, with: .color(.white), style: StrokeStyle(lineWidth: line, lineCap: .round, lineJoin: .round))
        }
        .accessibilityHidden(true)
    }
}
