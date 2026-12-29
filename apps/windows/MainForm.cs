using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace QuantiCalc
{
    internal sealed class MainForm : Form
    {
        // The app's pages live at this made-up address; every request to it
        // is answered from the www folder below (.example is reserved, so it
        // can never reach a real site).
        private const string Origin = "https://quanticalc.example/";
        private static readonly Color Background = Color.FromArgb(0x1b, 0x1c, 0x1f);

        private static readonly Dictionary<string, string> Mime =
            new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                [".html"] = "text/html; charset=utf-8",
                [".js"] = "text/javascript; charset=utf-8",
                [".mjs"] = "text/javascript; charset=utf-8",
                [".css"] = "text/css; charset=utf-8",
                [".json"] = "application/json",
                [".webmanifest"] = "application/manifest+json",
                [".wasm"] = "application/wasm",
                [".zip"] = "application/zip",
                [".whl"] = "application/zip",
                [".tar"] = "application/x-tar",
                [".png"] = "image/png",
                [".svg"] = "image/svg+xml",
                [".ico"] = "image/x-icon",
                [".txt"] = "text/plain; charset=utf-8",
            };

        private readonly string checkLog;
        private readonly string www;
        private readonly string dataDir;
        private readonly WebView2 web;
        private CoreWebView2Environment env;

        public int ExitCode { get; private set; }

        public MainForm(string checkLog)
        {
            this.checkLog = checkLog;
            www = Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "www"));
            dataDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "QuantiCalc");

            Text = "QuantiCalc";
            BackColor = Background;
            AutoScaleMode = AutoScaleMode.Dpi;
            MinimumSize = new Size(360, 560);
            StartPosition = FormStartPosition.Manual;
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); }
            catch (Exception) { /* the default icon */ }
            RestoreWindow();

            web = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Background };
            Controls.Add(web);
            Load += async (s, e) => await StartAsync();
            FormClosing += (s, e) => SaveWindow();
        }

        private async Task StartAsync()
        {
            try
            {
                CoreWebView2Environment.GetAvailableBrowserVersionString();
            }
            catch (WebView2RuntimeNotFoundException)
            {
                NoRuntime();
                return;
            }
            try
            {
                Directory.CreateDirectory(dataDir);
                env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(dataDir, "WebView2"));
                await web.EnsureCoreWebView2Async(env);
            }
            catch (Exception ex)
            {
                Fail("QuantiCalc couldn't start Microsoft Edge WebView2: " + ex.Message);
                return;
            }

            var core = web.CoreWebView2;
            var set = core.Settings;
            set.AreDevToolsEnabled = checkLog != null;
            set.IsStatusBarEnabled = false;
            set.AreBrowserAcceleratorKeysEnabled = false;   // no reload, find or browser shortcuts
            set.IsGeneralAutofillEnabled = false;
            set.IsPasswordAutosaveEnabled = false;
            set.IsSwipeNavigationEnabled = false;           // a swipe on a tablet doesn't go "back"
            set.IsZoomControlEnabled = true;                // Ctrl + wheel / pinch, for reading
            set.AreHostObjectsAllowed = false;
            set.IsWebMessageEnabled = false;

            core.AddWebResourceRequestedFilter(Origin + "*", CoreWebView2WebResourceContext.All);
            core.WebResourceRequested += Serve;
            core.NavigationStarting += (s, e) =>
            {
                if (e.Uri.StartsWith(Origin, StringComparison.OrdinalIgnoreCase)) return;
                e.Cancel = true;                            // links leave in the browser
                Program.OpenExternal(e.Uri);
            };
            core.NewWindowRequested += (s, e) =>
            {
                e.Handled = true;
                Program.OpenExternal(e.Uri);
            };
            core.DocumentTitleChanged += (s, e) =>
            {
                var t = core.DocumentTitle;
                Text = string.IsNullOrWhiteSpace(t) || t.StartsWith("http") ? "QuantiCalc" : t;
            };
            if (checkLog != null)
                core.NavigationCompleted += async (s, e) => await CheckAsync(e.IsSuccess);
            core.Navigate(Origin + "index.html");
        }

        /// <summary>Answers a request for the app's address from the www
        /// folder; anything outside it, or missing, is a 404.</summary>
        private void Serve(object sender, CoreWebView2WebResourceRequestedEventArgs e)
        {
            string path;
            try
            {
                var uri = new Uri(e.Request.Uri);
                var rel = Uri.UnescapeDataString(uri.AbsolutePath).TrimStart('/');
                if (rel.Length == 0 || rel.EndsWith("/")) rel += "index.html";
                path = Path.GetFullPath(Path.Combine(www, rel.Replace('/', Path.DirectorySeparatorChar)));
            }
            catch (Exception)
            {
                path = null;
            }
            if (path == null || !path.StartsWith(www + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
                || !File.Exists(path))
            {
                e.Response = env.CreateWebResourceResponse(null, 404, "Not Found", "Content-Type: text/plain");
                return;
            }
            string type;
            if (!Mime.TryGetValue(Path.GetExtension(path), out type)) type = "application/octet-stream";
            var body = new MemoryStream(File.ReadAllBytes(path));
            e.Response = env.CreateWebResourceResponse(body, 200, "OK",
                "Content-Type: " + type + "\r\nCache-Control: no-cache\r\nX-Content-Type-Options: nosniff");
        }

        // ---- the CI check: load, wait for Python, open Concrete, read the answer
        private bool checking;

        private async Task CheckAsync(bool navigated)
        {
            if (checking) return;
            checking = true;
            var log = new List<string> { "navigation: " + (navigated ? "ok" : "failed") };
            bool ok = false;
            try
            {
                var core = web.CoreWebView2;
                log.Add("WebView2 " + CoreWebView2Environment.GetAvailableBrowserVersionString());
                var ready = await Poll(core, "document.documentElement.dataset.qcReady || ''", v => v == "\"1\"", 180);
                log.Add("python ready: " + ready);
                if (ready)
                {
                    await core.ExecuteScriptAsync(
                        "(function(){var c=[].slice.call(document.querySelectorAll('.card'))" +
                        ".filter(function(b){return /Concrete/.test(b.textContent);})[0];" +
                        "if(c){c.click();}})()");
                    string answer = null;
                    ok = await Poll(core, "(document.getElementById('result')||{}).textContent || ''",
                        v => { answer = v; return v.Contains("CY") || v.Contains("yd"); }, 60);
                    log.Add("concrete answer: " + (answer ?? "").Substring(0, Math.Min(200, (answer ?? "").Length)));
                    var title = await core.ExecuteScriptAsync("document.title");
                    log.Add("title: " + title);
                }
            }
            catch (Exception ex)
            {
                log.Add("error: " + ex);
            }
            log.Add(ok ? "CHECK OK" : "CHECK FAILED");
            try { File.WriteAllLines(checkLog, log); } catch (Exception) { /* CI reads the exit code too */ }
            ExitCode = ok ? 0 : 1;
            Close();
        }

        private static async Task<bool> Poll(CoreWebView2 core, string script, Func<string, bool> done, int seconds)
        {
            var until = DateTime.UtcNow.AddSeconds(seconds);
            while (DateTime.UtcNow < until)
            {
                var v = await core.ExecuteScriptAsync(script);
                if (v != null && done(v)) return true;
                await Task.Delay(500);
            }
            return false;
        }

        // ---- no WebView2 (rare: it comes with Windows 11 and current Windows 10)
        private void NoRuntime()
        {
            const string url = "https://developer.microsoft.com/microsoft-edge/webview2/";
            if (checkLog != null) { Fail("Microsoft Edge WebView2 Runtime is not installed."); return; }
            var r = MessageBox.Show(this,
                "QuantiCalc needs the Microsoft Edge WebView2 Runtime, which comes with Windows 11 " +
                "and current Windows 10.\n\nOpen Microsoft's download page now?",
                "QuantiCalc", MessageBoxButtons.YesNo, MessageBoxIcon.Information);
            if (r == DialogResult.Yes) Program.OpenExternal(url);
            ExitCode = 1;
            Close();
        }

        private void Fail(string message)
        {
            if (checkLog != null)
            {
                try { File.WriteAllText(checkLog, message + "\r\nCHECK FAILED\r\n"); } catch (Exception) { }
            }
            else
            {
                MessageBox.Show(this, message, "QuantiCalc", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            ExitCode = 1;
            Close();
        }

        // ---- the window comes back where it was left
        private string WindowFile => Path.Combine(dataDir, "window.txt");

        private void RestoreWindow()
        {
            var area = Screen.PrimaryScreen.WorkingArea;
            var size = new Size(Math.Min(1180, area.Width), Math.Min(860, area.Height));
            Bounds = new Rectangle(area.X + (area.Width - size.Width) / 2,
                                   area.Y + (area.Height - size.Height) / 2, size.Width, size.Height);
            try
            {
                var p = File.ReadAllText(WindowFile).Trim().Split(',');
                var r = new Rectangle(int.Parse(p[0], CultureInfo.InvariantCulture),
                                      int.Parse(p[1], CultureInfo.InvariantCulture),
                                      int.Parse(p[2], CultureInfo.InvariantCulture),
                                      int.Parse(p[3], CultureInfo.InvariantCulture));
                foreach (var s in Screen.AllScreens)
                {
                    if (s.WorkingArea.IntersectsWith(r) && r.Width >= 300 && r.Height >= 300)
                    {
                        Bounds = r;
                        break;
                    }
                }
                if (p.Length > 4 && p[4] == "max") WindowState = FormWindowState.Maximized;
            }
            catch (Exception) { /* first run */ }
        }

        private void SaveWindow()
        {
            if (checkLog != null) return;
            try
            {
                Directory.CreateDirectory(dataDir);
                var r = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds;
                File.WriteAllText(WindowFile, string.Join(",",
                    r.X.ToString(CultureInfo.InvariantCulture), r.Y.ToString(CultureInfo.InvariantCulture),
                    r.Width.ToString(CultureInfo.InvariantCulture), r.Height.ToString(CultureInfo.InvariantCulture),
                    WindowState == FormWindowState.Maximized ? "max" : "normal"));
            }
            catch (Exception) { /* not saved: it opens centered next time */ }
        }
    }
}
