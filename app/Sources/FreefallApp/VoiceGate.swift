import Foundation

// Short local buffer of 40 ms, 24 kHz, mono PCM16 frames. Emit one complete
// utterance after a pause. Nothing partial is sent to the transcription service.
struct VoiceGate {
    private var room = 0.002
    private var frames = [Data]()
    private var active = false
    private var hits = 0
    private var quiet = 0
    private var loud = 0
    private var saturated = false
    mutating func feed(_ data: Data) -> [Data]? {
        guard data.count == 1920 else { return nil }
        let energy: Double = data.withUnsafeBytes { raw in
            var sum = 0.0
            for i in stride(from:0,to:raw.count,by:2) {
                let a = Double(Int16(littleEndian:raw.loadUnaligned(fromByteOffset:i,as:Int16.self))) / 32768
                sum += a*a
            }
            return sqrt(sum/960)
        }
        let voiced = energy > max(0.005, min(0.042,room * (active ? 2.0 : 3.5)))
        quiet = voiced ? 0 : quiet + 1
        if saturated {
            if quiet >= 20 {self = VoiceGate()}
            return nil
        }
        frames.append(data)
        if !active {
            if frames.count>9 {frames.removeFirst()}
            if !voiced { room = room * 0.95 + energy * 0.05 }
            hits = voiced ? hits + 1 : 0
            if hits >= 3 {active = true; loud = hits}
            return nil
        }
        if voiced { loud += 1 }
        if frames.count >= 500 { frames.removeAll(); saturated = true; return nil }
        guard quiet >= 18 else {return nil}
        defer {self = VoiceGate()}
        return loud >= 6 ? frames : nil
    }
}
