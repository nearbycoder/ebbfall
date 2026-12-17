// Plays a web build in Safari's engine (WKWebView), off screen, and photographs it.
//   swift tools/safaritest.swift <build dir> <out prefix> [--dev "-mission m03 -autopilot"] [--query pack=phone] [--at 10,20,40] [--size 1600x900] [--ua phone] [--press 2] [--inject file.js]
// --press  second at which to press the button on the loading page (phones wait for one)
import AppKit
import WebKit

let args = Array(CommandLine.arguments.dropFirst()), dir = args[0], out = args[1]
func opt(_ n: String) -> String? { guard let i = args.firstIndex(of: "--" + n), i + 1 < args.count else { return nil }; return args[i + 1] }
let size = (opt("size") ?? "1600x900").split(separator: "x").map { CGFloat(Double($0)!) }, shots = (opt("at") ?? "10").split(separator: ",").map { Double($0)! }.sorted(), port = Int.random(in: 9400...9900), phone = opt("ua") == "phone"

final class Seen: NSWindow { override var occlusionState: NSWindow.OcclusionState { [.visible] } }      // WebKit stops drawing for a window nobody can see
final class Tester: NSObject, WKScriptMessageHandler, WKNavigationDelegate {
    var web: WKWebView!, window: Seen!, server = Process(), began = Date(), logs: [String] = [], left = shots, pressed = false, ready = false
    func start() {
        server.executableURL = URL(fileURLWithPath: "/usr/bin/python3"); server.arguments = ["-m", "http.server", String(port), "--bind", "127.0.0.1", "--directory", dir]; server.standardError = FileHandle.nullDevice; server.standardOutput = FileHandle.nullDevice; try! server.run(); Thread.sleep(forTimeInterval: 1)
        let c = WKWebViewConfiguration(); c.websiteDataStore = .nonPersistent(); c.mediaTypesRequiringUserActionForPlayback = []
        let spy = "for(const k of ['log','warn','error']){const o=console[k];console[k]=(...a)=>{webkit.messageHandlers.log.postMessage(k+': '+a.map(String).join(' '));o.apply(console,a)}};addEventListener('error',e=>webkit.messageHandlers.log.postMessage('EXCEPTION: '+e.message));addEventListener('unhandledrejection',e=>webkit.messageHandlers.log.postMessage('EXCEPTION: '+e.reason));(()=>{const r=requestAnimationFrame.bind(window),g=window.__gap=[],c=window.__run=[];let l=0;(function f(t){if(l)g.push(t-l);l=t;r(f)})();window.requestAnimationFrame=f=>r(t=>{const a=performance.now();f(t);c.push(performance.now()-a)})})()"
        c.userContentController.addUserScript(WKUserScript(source: spy, injectionTime: .atDocumentStart, forMainFrameOnly: true)); if let p = opt("inject"), let js = try? String(contentsOfFile: p, encoding: .utf8) { c.userContentController.addUserScript(WKUserScript(source: js, injectionTime: .atDocumentStart, forMainFrameOnly: true)) }; c.userContentController.add(self, name: "log")
        web = WKWebView(frame: NSRect(x: 0, y: 0, width: size[0], height: size[1]), configuration: c); web.navigationDelegate = self; if phone { web.customUserAgent = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1" }
        window = Seen(contentRect: NSRect(x: -6000, y: 0, width: size[0], height: size[1]), styleMask: [.borderless], backing: .buffered, defer: false); window.contentView = web; window.orderBack(nil)
        var q = [opt("query"), opt("dev").map { "dev=" + $0.addingPercentEncoding(withAllowedCharacters: .alphanumerics)! }].compactMap { $0 }.joined(separator: "&"); if !q.isEmpty { q = "?" + q }
        began = Date(); web.load(URLRequest(url: URL(string: "http://127.0.0.1:\(port)/\(q)")!)); Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [self] _ in tick() }
    }
    func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage) { logs.append(String(format: "%6.2f ", -began.timeIntervalSinceNow) + String("\(m.body)".prefix(600))) }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { print("the page's process died at \(-began.timeIntervalSinceNow) s"); finish() }
    func tick() {
        let now = -began.timeIntervalSinceNow; if let p = opt("press").flatMap(Double.init), now > p, !pressed { pressed = true; web.evaluateJavaScript("document.getElementById('go').click()") }
        if !ready { web.evaluateJavaScript("(performance.getEntriesByName('ebbfall-ready')[0]||{}).startTime||0") { [self] v, _ in if !ready, let t = v as? Double, t > 0 { ready = true; print(String(format: "playable after %.2f s", t / 1000)) } } }
        guard let s = left.first, now >= s else { return }; left.removeFirst()
        web.takeSnapshot(with: nil) { [self] image, _ in
            if let t = image?.tiffRepresentation, let b = NSBitmapImageRep(data: t)?.representation(using: .png, properties: [:]) { try? b.write(to: URL(fileURLWithPath: "\(out)_\(Int(s)).png")) }
            if left.isEmpty { web.evaluateJavaScript("(()=>{const s=a=>a.slice(-600).sort((a,b)=>a-b),q=(g,p)=>g[Math.floor((g.length-1)*p)].toFixed(1),g=s(__gap),c=s(__run),v=document.getElementById('unity-canvas');return 'frames (last '+g.length+'): middle '+q(g,.5)+' ms, slowest twentieth '+q(g,.95)+' ms | code '+q(c,.5)+' ms, slowest '+q(c,.95)+' ms | canvas '+v.width+'x'+v.height+' | heap '+((window.ebbfall?.Module?.HEAPU8?.length||0)/1048576|0)+' MB'})()") { [self] v, e in print(v ?? e ?? ""); weigh(); finish() } }
        }
    }
    /// What the page's process holds. Phones close a tab somewhere above 1.5 GB, older ones near 1 GB.
    func weigh() {
        guard let pid = web.value(forKey: "_webProcessIdentifier") as? Int32 else { return }; let p = Process(), pipe = Pipe(); p.executableURL = URL(fileURLWithPath: "/usr/bin/footprint"); p.arguments = [String(pid)]; p.standardOutput = pipe; p.standardError = FileHandle.nullDevice; guard (try? p.run()) != nil else { return }
        let text = String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""; print(text.split(separator: "\n").filter { $0.contains("MB") }.prefix(12).joined(separator: "\n"))
    }
    func finish() { server.terminate(); try? logs.joined(separator: "\n").write(toFile: out + ".log", atomically: true, encoding: .utf8); let bad = logs.filter { $0.range(of: "error|exception|warn", options: [.regularExpression, .caseInsensitive]) != nil }; print("\(bad.count) notable log lines of \(logs.count)"); print(bad.prefix(40).joined(separator: "\n")); exit(0) }
}
let app = NSApplication.shared; app.setActivationPolicy(.prohibited); let t = Tester(); t.start(); app.run()
