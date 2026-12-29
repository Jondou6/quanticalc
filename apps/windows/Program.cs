// QuantiCalc for Windows: the touch screens of the phone apps (apps/web) in
// Microsoft Edge WebView2, for Windows tablets and for desktop PCs with a
// mouse and keyboard (Dec 29, Jon). Offline: every file is served from the
// app's own www folder, nothing is fetched from the internet. No account,
// no ads, no tracking.
//
//   QuantiCalc.exe                    the app
//   QuantiCalc.exe --check LOG        CI: load, run a calculator, exit 0 or 1
using System;
using System.Diagnostics;
using System.Windows.Forms;

namespace QuantiCalc
{
    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            string checkLog = null;
            for (int i = 0; i < args.Length; i++)
            {
                if (args[i] == "--check")
                    checkLog = i + 1 < args.Length ? args[i + 1] : "quanticalc-check.txt";
            }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            var form = new MainForm(checkLog);
            Application.Run(form);
            return form.ExitCode;
        }

        /// <summary>Opens a web or mail link in the person's own browser or
        /// mail app; nothing else (no files, no other schemes).</summary>
        internal static void OpenExternal(string uri)
        {
            if (!Uri.TryCreate(uri, UriKind.Absolute, out var u)) return;
            if (u.Scheme != Uri.UriSchemeHttps && u.Scheme != Uri.UriSchemeHttp &&
                u.Scheme != Uri.UriSchemeMailto) return;
            try { Process.Start(new ProcessStartInfo(u.AbsoluteUri) { UseShellExecute = true }); }
            catch (Exception) { /* no browser: nothing to do */ }
        }
    }
}
