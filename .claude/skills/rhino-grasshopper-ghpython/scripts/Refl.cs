// Reflection lookup over a shipped Rhino assembly. Built and run by rhino-api.sh.
// Query form: Namespace.Type::Member   or   Type::Member   or   Type   (lists nothing; checks the type)
// Exit code: 0 if every query resolved, 1 if any type or member was missing.
//
// Two hosts, one source:
//   Rhino 7 ships a .NET Framework RhinoCommon. rhino-api.sh builds this file with mono's mcs and
//   loads the DLL reflection-only under mono.
//   Rhino 9 ships a .NET 10 RhinoCommon. Mono cannot load its types (five REFLECTION-FAILED
//   TypeLoadException lines on 2026-12-01). rhino-api.sh builds this file with the .NET SDK
//   (NETCOREAPP defined) and runs it on the .NET 10 runtime bundled inside Rhino 9.app, loading
//   the DLL into a collectible AssemblyLoadContext that resolves references from the app bundle.
//   Nothing in RhinoCommon executes: only metadata is read.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
#if NETCOREAPP
using System.Runtime.Loader;
#endif

class Refl {
  const BindingFlags All = BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.FlattenHierarchy;

  static Type[] LoadTypes(string dll) {
    string dir = Path.GetDirectoryName(dll);
    // Rhino 9 keeps Grasshopper.dll under ManagedPlugIns; RhinoCommon and Eto sit three levels up.
    var probe = new List<string> { dir };
    DirectoryInfo d = new DirectoryInfo(dir);
    while (d != null && d.Name != "Resources") d = d.Parent;
    if (d != null) probe.Add(d.FullName);
    Func<AssemblyName, string> find = n => probe.Select(p => Path.Combine(p, n.Name + ".dll")).FirstOrDefault(File.Exists);
    Assembly asm;
#if NETCOREAPP
    var ctx = new AssemblyLoadContext("rhino-api", true);
    ctx.Resolving += (c, n) => { string p = find(n); return p == null ? null : c.LoadFromAssemblyPath(p); };
    asm = ctx.LoadFromAssemblyPath(Path.GetFullPath(dll));
#else
    AppDomain.CurrentDomain.ReflectionOnlyAssemblyResolve += (s, e) => {
      try { return Assembly.ReflectionOnlyLoad(e.Name); } catch {
        string p = find(new AssemblyName(e.Name));
        return p != null ? Assembly.ReflectionOnlyLoadFrom(p) : null;
      }
    };
    asm = Assembly.ReflectionOnlyLoadFrom(dll);
#endif
    try { return asm.GetTypes(); }
    catch (ReflectionTypeLoadException ex) { return ex.Types.Where(t => t != null).ToArray(); }
  }

  static int Main(string[] a) {
    Type[] types = LoadTypes(a[0]);
    int missing = 0;
    for (int i = 1; i < a.Length; i++) {
      string q = a[i];
      string[] parts = q.Split(new[] { "::" }, StringSplitOptions.None);
      string tq = parts[0], mq = parts.Length > 1 ? parts[1] : null;
      List<Type> hits = types.Where(t => t.FullName == tq).ToList();
      if (hits.Count == 0) hits = types.Where(t => t.Name == tq && t.IsPublic).ToList();
      if (hits.Count == 0) { Console.WriteLine("TYPE-MISSING    " + q); missing++; continue; }
      foreach (Type t in hits) {
        if (mq == null) { Console.WriteLine("TYPE-PRESENT    " + t.FullName); continue; }
        MemberInfo[] all;
        try { all = t.GetMembers(All); }
        catch (Exception ex) {
          Console.WriteLine("REFLECTION-FAILED " + t.FullName + " (" + ex.GetType().Name + "). Fall back to: ikdasm <dll> | grep '" + t.Name + "::" + mq + "'");
          missing++; continue;
        }
        MemberInfo[] exact = all.Where(m => m.Name == mq).ToArray();
        if (exact.Length > 0) {
          foreach (MemberInfo m in exact) Console.WriteLine("PRESENT         " + t.FullName + "::" + Describe(m));
          continue;
        }
        missing++;
        Console.WriteLine("MEMBER-MISSING  " + t.FullName + "::" + mq);
        // Near misses. A singular/plural or casing slip is the usual cause, so show what does exist.
        string stem = mq.Length > 5 ? mq.Substring(0, mq.Length - 1) : mq;
        IEnumerable<string> near = all.Select(m => m.Name).Distinct()
          .Where(n => n.IndexOf(stem, StringComparison.OrdinalIgnoreCase) >= 0
                   || mq.IndexOf(n, StringComparison.OrdinalIgnoreCase) >= 0 && n.Length > 4)
          .OrderBy(n => n).Take(12);
        foreach (string n in near)
          foreach (MemberInfo m in all.Where(x => x.Name == n)) Console.WriteLine("  did you mean  " + Describe(m));
      }
    }
    return missing == 0 ? 0 : 1;
  }

  static string Describe(MemberInfo m) {
    try { return "[" + m.MemberType + "] " + m; } catch (Exception e) { return m.Name + " (signature unreadable: " + e.GetType().Name + ")"; }
  }
}
