import SwiftUI
import FreefallClient
import FreefallCore

enum Console {
    static let cyan = Theme.Cursor.highlight
    static let ocean = Color(red: 0.025, green: 0.072, blue: 0.135)
    static let night = Color(red: 0.012, green: 0.034, blue: 0.073)
    static let rim = cyan.opacity(0.19)
    static let caption = Font.system(size:10,weight:.semibold,design:.monospaced)
}

struct ConsoleButton: ButtonStyle {
    @ViewState private var hover = false
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size:13, weight:.medium))
            .frame(width:29,height:29)
            .background(Circle().fill(Console.cyan.opacity(configuration.isPressed ? 0.22 : hover ? 0.13 : 0.045)))
            .overlay(Circle().stroke(Console.cyan.opacity(hover ? 0.6 : 0.16),lineWidth:0.7))
            .contentShape(Circle())
            .onHover { hover = $0 }
    }
}

/// Only the instrument redraws. The rest of the panel never subscribes to the pointer clock.
struct JarvisInstrument: View {
    @ObservedObject private var palette = JarvisPalette.shared
    let model: BuddyModel
    let state: BuddyState
    let compact: Bool
    var body: some View {
        let reduce = Theme.Motion.reduce
        let side: CGFloat = compact ? 68 : 98
        TimelineView(.animation(minimumInterval: state == .listening ? 1.0/24 : 1.0/15, paused: reduce)) { tick in
            let time = reduce ? 0.0 : tick.date.timeIntervalSinceReferenceDate.truncatingRemainder(dividingBy: 720)
            let level = state == .listening ? min(1,model.micLevel) : 0
            ZStack {
                Canvas { ctx, size in
                    let h = size.height/2
                    let w = size.width/2
                    let gap = side*0.55
                    let available = w-gap
                    guard available > 0 else { return }
                    let c = palette.red ? Color.red : (state == .idle ? Console.cyan : state.dot)
                    ctx.translateBy(x:w,y:h)
                    for sign in [CGFloat(-1),1] {
                        var bars=Path()
                        let count = max(1, Int(available/3.5))
                        for i in 0...count {
                            let z=Double(i)/Double(count)
                            let x=sign*(gap+available*z)
                            let phase=sin(19*z-1.6*time)+0.45*sin(45*z+2*time)
                            let wave=pow(1-z,1.25)*(0.18+abs(phase)*0.82)
                            let height=0.75+wave*(state == .listening ? 9+level*26 : 9)
                            bars.move(to:CGPoint(x:x,y:-height))
                            bars.addLine(to:CGPoint(x:x,y:height))
                        }
                        let grad=Gradient(colors:[c.opacity(0.96),(palette.red ? Color.orange : Theme.Cursor.blue).opacity(0.77),c.opacity(0.17)])
                        ctx.stroke(bars,with:.linearGradient(grad,startPoint:CGPoint(x:sign*gap,y:0),endPoint:CGPoint(x:sign*w,y:0)), style:StrokeStyle(lineWidth:1.45,lineCap:.round))
                    }
                }
                JarvisCore(state:state,time:time,level:level)
                    .frame(width:side,height:side)
                    .shadow(color: (state == .idle ? Theme.Cursor.blue : state.dot).opacity(0.36),radius:11)
            }.frame(height:side+4)
        }
        .accessibilityHidden(true)
    }
}

struct ConsoleModes: View {
    @Binding var mode: InputMode
    let driveAllowed: Bool
    func icon(_ m:InputMode)->String {
        switch m {
        case .dryRun: return "eye"
        case .background: return "square.stack.3d.up"
        case .drive: return "cursorarrow"
        case .guide: return "map"
        }
    }
    var body: some View {
        HStack(spacing:4) {
            ForEach(InputMode.allCases,id:\.self) { m in
                let selected = m == mode
                let locked = m == .drive && !driveAllowed
                Button { if !locked { mode = m } } label: {
                    VStack(spacing:5) {
                        Image(systemName:icon(m)).font(.system(size:14,weight:.medium)).frame(height:16)
                        Text(m.title).font(.system(size:11,weight:.medium)).lineLimit(1)
                    }
                    .foregroundStyle(selected ? Console.cyan : locked ? P.ink3 : P.ink2)
                    .frame(maxWidth:.infinity).frame(height:51)
                    .background(RoundedRectangle(cornerRadius:9).fill(selected ? Theme.Cursor.blue.opacity(0.18) : .clear))
                    .overlay(RoundedRectangle(cornerRadius:9).stroke(selected ? Console.cyan.opacity(0.56) : .clear,lineWidth:0.8))
                    .contentShape(Rectangle())
                }.buttonStyle(.plain)
                 .disabled(locked)
                 .help(locked ? "Enable Drive in Settings first" : m.note)
                 .accessibilityLabel(m.title)
                 .accessibilityAddTraits(selected ? .isSelected : [])
            }
        }.padding(3)
        .background(RoundedRectangle(cornerRadius:11).fill(.black.opacity(0.23)))
        .overlay(RoundedRectangle(cornerRadius:11).stroke(Console.rim,lineWidth:0.7))
        .animation(Theme.Motion.snappy,value:mode)
    }
}
