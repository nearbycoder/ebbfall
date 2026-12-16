using System;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Test switches: the command line on desktop, the page address on the web ("index.html?ui=lab&amp;mission=sandbox", or "?dev=-ui+lab").</summary>
    public static class UiArgs
    {
        static string[] _args;
        public static string Get(string name)
        {
            if (_args == null)
            {
                if (Application.platform != RuntimePlatform.WebGLPlayer) _args = Environment.GetCommandLineArgs();
                else
                {
                    var u = Application.absoluteURL ?? ""; int q = u.IndexOf('?'); var parts = q < 0 ? Array.Empty<string>() : u.Substring(q + 1).Split('&'); _args = new string[parts.Length * 2];
                    for (int i = 0; i < parts.Length; i++) { int e = parts[i].IndexOf('='); _args[i * 2] = "-" + (e < 0 ? parts[i] : parts[i].Substring(0, e)); _args[i * 2 + 1] = e < 0 ? "" : Uri.UnescapeDataString(parts[i].Substring(e + 1)); }
                    var dev = Environment.GetCommandLineArgs(); int n0 = _args.Length; Array.Resize(ref _args, n0 + dev.Length); dev.CopyTo(_args, n0);      // the page passes ?dev=-ui+lab on as arguments
                }
            }
            int n = Array.IndexOf(_args, "-" + name); return n < 0 ? null : n + 1 < _args.Length ? _args[n + 1] : "";
        }
        public static bool Has(string name) => Get(name) != null;
    }
}
