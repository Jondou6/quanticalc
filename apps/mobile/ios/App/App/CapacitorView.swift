import SwiftUI
import UIKit
import Capacitor

public struct CapacitorView: UIViewControllerRepresentable {
    public func makeUIViewController(context: Context) -> CAPBridgeViewController {
        QuantiCalcViewController()
    }

    public func updateUIViewController(_ vc: CAPBridgeViewController, context: Context) {}
}

/// The Capacitor view with the app's own plugins registered.
class QuantiCalcViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(QCPrintPlugin())
    }
}

/// Print / PDF (Dec 30): WKWebView ignores window.print(), so the button
/// opens the system print sheet with the page laid out by its print styles.
/// The sheet's Share button saves or sends it as a PDF.
@objc(QCPrintPlugin)
public class QCPrintPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "QCPrintPlugin"
    public let jsName = "QCPrint"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "print", returnType: CAPPluginReturnPromise)
    ]

    @objc func print(_ call: CAPPluginCall) {
        let name = call.getString("name") ?? "QuantiCalc"
        DispatchQueue.main.async {
            guard let web = self.bridge?.webView else {
                call.reject("The page isn't ready to print")
                return
            }
            let info = UIPrintInfo(dictionary: nil)
            info.outputType = .general
            info.jobName = name
            let pc = UIPrintInteractionController.shared
            pc.printInfo = info
            pc.printFormatter = web.viewPrintFormatter()
            let done: UIPrintInteractionController.CompletionHandler = { _, completed, error in
                if let error = error {
                    call.reject(error.localizedDescription)
                } else {
                    call.resolve(["printed": completed])
                }
            }
            if UIDevice.current.userInterfaceIdiom == .pad {
                let b = web.bounds
                let from = CGRect(x: b.midX, y: b.maxY - 80, width: 1, height: 1)
                pc.present(from: from, in: web, animated: true, completionHandler: done)
            } else {
                pc.present(animated: true, completionHandler: done)
            }
        }
    }
}
