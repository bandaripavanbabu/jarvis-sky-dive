import AVFoundation
import AppKit
import FreefallClient
import Vision
import WebKit

/// The viewer accepts display data only. Camera and image selection require local clicks.
final class Atlas: NSObject, NSWindowDelegate, WKNavigationDelegate, WKUIDelegate {
  static let shared = Atlas()
  private var window: NSWindow?
  private var web: WKWebView?
  private var button: NSButton?
  private var tracking: HandVision?
  private var generation = 0
  private var launchHands = false
  private var loaded = false

  func openWithAuthorizedHands() {
    guard window == nil, AVCaptureDevice.authorizationStatus(for: .video) == .authorized else { return }
    launchHands = true
    display(AtlasEvent("globe"))
  }

  private var pending: AtlasEvent?

  func display(_ event: AtlasEvent) {
    switch event.view {
    case "close":
      close()
      return
    case "red", "blue":
      JarvisPalette.shared.red = event.view == "red"
      if loaded { send(event) }
      return
    case "split", "join":
      if loaded { send(event) }
      return
    case "globe", "inspect": break
    default: return
    }
    if window == nil { create() }
    if loaded { send(event) } else { pending = event }
    window?.makeKeyAndOrderFront(nil)
    NSApp.activate(ignoringOtherApps: true)
  }

  private func create() {
    guard let root = Bundle.main.resourceURL?.appendingPathComponent("Atlas") else { return }
    let config = WKWebViewConfiguration()
    config.websiteDataStore = .nonPersistent()
    let view = WKWebView(frame: .zero, configuration: config)
    view.navigationDelegate = self
    view.uiDelegate = self
    let panel = NSWindow(
      contentRect: NSRect(x: 0, y: 0, width: 960, height: 640),
      styleMask: [.titled, .closable, .resizable, .miniaturizable],
      backing: .buffered, defer: false)
    panel.isReleasedWhenClosed = false
    panel.minSize = NSSize(width: 600, height: 460)
    panel.title = "Jarvis Sky Dive  /  Atlas"
    panel.appearance = NSAppearance(named: .darkAqua)
    panel.delegate = self
    panel.contentView = view
    let toggle = NSButton(title: "Hands · Off", target: self, action: #selector(toggleHands))
    toggle.bezelStyle = .rounded
    toggle.frame.size = NSSize(width: 172, height: 26)
    toggle.toolTip = "Use the camera to rotate and zoom inside Atlas. Click again to stop."
    let control = NSTitlebarAccessoryViewController()
    control.layoutAttribute = .right
    control.view = toggle
    panel.addTitlebarAccessoryViewController(control)
    web = view
    window = panel
    button = toggle
    panel.center()
    view.loadFileURL(root.appendingPathComponent("index.html"), allowingReadAccessTo: root)
  }

  func webView(_ view: WKWebView, didFinish navigation: WKNavigation!) {
    guard view === web else { return }
    loaded = true
    if launchHands {
      launchHands = false
      if window?.isVisible == true, AVCaptureDevice.authorizationStatus(for: .video) == .authorized {
        toggleHands()
      }
    }
    if let event = pending {
      send(event)
      pending = nil
    }
  }

  private func send(_ event: AtlasEvent) {
    let args: [String: Any] = [
      "view": event.view, "names": event.names ?? [],
      "coords": event.coords ?? [], "km": event.km ?? 0,
      "red": JarvisPalette.shared.red,
    ]
    web?.callAsyncJavaScript(
      "present(data)", arguments: ["data": args], in: nil, in: .page, completionHandler: nil)
  }

  func webView(
    _ view: WKWebView, decidePolicyFor action: WKNavigationAction,
    decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
  ) {
    let entry = Bundle.main.resourceURL?.appendingPathComponent("Atlas/index.html").absoluteURL
    decisionHandler(
      action.request.url == entry && action.targetFrame?.isMainFrame == true ? .allow : .cancel)
  }

  func webView(
    _ view: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void
  ) {
    guard view === web, frame.isMainFrame, let window else {
      completionHandler(nil)
      return
    }
    let chooser = NSOpenPanel()
    chooser.allowedContentTypes = [.png, .jpeg]
    chooser.beginSheetModal(for: window) { result in
      completionHandler(result == .OK ? chooser.urls : nil)
    }
  }

  @objc private func toggleHands() {
    if tracking != nil {
      stopHands()
      return
    }
    guard loaded else { return }
    generation += 1
    let ticket = generation
    button?.isEnabled = false
    AVCaptureDevice.requestAccess(for: .video) { granted in
      DispatchQueue.main.async { [weak self] in
        guard let self, self.generation == ticket, self.window?.isVisible == true else { return }
        self.button?.isEnabled = true
        guard granted else {
          self.button?.title = "Camera denied"
          return
        }
        let sensor = HandVision()
        self.tracking = sensor
        self.button?.title = "Hands · Stop"
        sensor.report = { [weak self] data in
          DispatchQueue.main.async {
            guard let self, self.generation == ticket, self.tracking != nil else { return }
            if let state = data["camera"] as? String {
              if state != "ready" {
                self.stopHands()
                self.button?.title = "Camera unavailable"
              }
              return
            }
            if let t = data["stamp"] as? Double, ProcessInfo.processInfo.systemUptime - t > 0.15 {
              return
            }
            self.web?.callAsyncJavaScript(
              "track(frame)", arguments: ["frame": data],
              in: nil, in: .page, completionHandler: nil)
          }
        }
        sensor.start()
      }
    }
  }

  private func stopHands() {
    launchHands = false
    generation += 1
    if let sensor = tracking {
      sensor.queue.async {
        sensor.capture.stopRunning()
        sensor.report = nil
      }
    }
    tracking = nil
    button?.title = "Hands · Off"
    button?.isEnabled = true
    web?.evaluateJavaScript("resetHands()", completionHandler: nil)
  }

  func close() { window?.close() }
  func windowWillMiniaturize(_ notification: Notification) { stopHands() }
  func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { stopHands() }
  func windowWillClose(_ notification: Notification) {
    stopHands()
    window = nil
    button = nil
    web = nil
    pending = nil
    loaded = false
  }
}

final class HandVision: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
  static let serial = DispatchQueue(label: "jarvis.hands", qos: .userInteractive)
  let queue = HandVision.serial
  let capture = AVCaptureSession()
  let request = VNDetectHumanHandPoseRequest()
  let keys: [VNHumanHandPoseObservation.JointName] = [
    .wrist, .thumbCMC, .thumbMP, .thumbIP, .thumbTip, .indexMCP, .indexPIP, .indexDIP, .indexTip,
    .middleMCP, .middlePIP, .middleDIP, .middleTip, .ringMCP, .ringPIP, .ringDIP, .ringTip,
    .littleMCP, .littlePIP, .littleDIP, .littleTip,
  ]
  var last = 0.0
  var report: (([String: Any]) -> Void)?
  func start() {
    queue.async { [self] in
      if capture.inputs.isEmpty {
        guard
          let camera = AVCaptureDevice.default(
            .builtInWideAngleCamera, for: .video, position: .unspecified)
            ?? AVCaptureDevice.default(for: .video),
          let input = try? AVCaptureDeviceInput(device: camera), capture.canAddInput(input)
        else {
          report?(["camera": "unavailable"])
          return
        }
        capture.beginConfiguration()
        if capture.canSetSessionPreset(.iFrame960x540) {
          capture.sessionPreset = .iFrame960x540
        } else if capture.canSetSessionPreset(.hd1280x720) {
          capture.sessionPreset = .hd1280x720
        }
        capture.addInput(input)
        let output = AVCaptureVideoDataOutput()
        output.alwaysDiscardsLateVideoFrames = true
        output.videoSettings = [
          kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarFullRange
        ]
        output.setSampleBufferDelegate(self, queue: queue)
        guard capture.canAddOutput(output) else {
          capture.commitConfiguration()
          report?(["camera": "unavailable"])
          return
        }
        capture.addOutput(output)
        if let c = output.connection(with: .video), c.isVideoMirroringSupported {
          c.automaticallyAdjustsVideoMirroring = false
          c.isVideoMirrored = false
        }
        capture.commitConfiguration()
        request.maximumHandCount = 2
      }
      capture.startRunning()
      report?(["camera": capture.isRunning ? "ready" : "unavailable"])
    }
  }
  func captureOutput(
    _ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer,
    from connection: AVCaptureConnection
  ) {
    guard let buf = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
    last = ProcessInfo.processInfo.systemUptime
    autoreleasepool {
      let handler = VNImageRequestHandler(cvPixelBuffer: buf, orientation: .up)
      guard (try? handler.perform([request])) != nil else {
        report?(["hands": []])
        return
      }
      var hands = [[[Double]]]()
      for obs in request.results ?? [] {
        guard let pts = try? obs.recognizedPoints(.all) else { continue }
        var a = [[Double]]()
        for key in keys {
          if let p = pts[key], p.confidence > 0.12 {
            a.append([1 - p.location.x, 1 - p.location.y, Double(p.confidence)])
          } else {
            a.append([0, 0, 0])
          }
        }
        hands.append(a)
      }
      report?([
        "stamp": last, "hands": hands,
        "aspect": Double(CVPixelBufferGetWidth(buf)) / Double(CVPixelBufferGetHeight(buf)),
      ])
    }
  }
}
