using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

internal static class Launcher
{
    private static readonly byte[] Magic = Encoding.ASCII.GetBytes("CLNWB001");
    private static readonly Regex Address = new Regex(@"http://127\.0\.0\.1:\d+/?");
    private static int browserOpened;

    [STAThread]
    private static int Main(string[] args)
    {
        AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling", false);
        AppContext.SetSwitch("Switch.System.IO.BlockLongPaths", false);
        Console.OutputEncoding = Encoding.UTF8;
        bool quiet = args.Contains("--no-browser");
        try
        {
            if (args.Where(arg => arg != "--no-browser").SequenceEqual(new[] {"--version"}))
            {
                Console.WriteLine(ReleaseConfig.Name + " " + ReleaseConfig.Tag + " (" + ReleaseConfig.Commit + ")");
                return 0;
            }
            string root = Environment.GetEnvironmentVariable("CLONETIMER_WORKBENCH_HOME");
            if (String.IsNullOrWhiteSpace(root))
            {
                root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "ClonetimerWorkbench");
            }
            string project = Path.Combine(Path.GetFullPath(root), ReleaseConfig.Name);
            string install = Install(project);
            string state = Path.Combine(project, "data");
            Directory.CreateDirectory(ExtendedFilePath(state));
            return Run(install, state, args.Where(arg => arg != "--no-browser").ToArray(), !quiet);
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(ReleaseConfig.Name + ": " + error.Message);
            if (!quiet && !Console.IsInputRedirected)
            {
                Console.Error.WriteLine("Press Enter to close.");
                Console.ReadLine();
            }
            return 1;
        }
    }

    private static string Install(string root)
    {
        string self = Assembly.GetExecutingAssembly().Location;
        using (var file = File.OpenRead(self))
        using (var reader = new BinaryReader(file, Encoding.UTF8, true))
        {
            const int footerSize = 48;
            if (file.Length < footerSize) throw new InvalidDataException("Missing application payload.");
            file.Seek(-footerSize, SeekOrigin.End);
            long size = reader.ReadInt64();
            byte[] expected = reader.ReadBytes(32);
            long offset = file.Length - footerSize - size;
            if (!reader.ReadBytes(8).SequenceEqual(Magic) || size <= 0 || offset < 0)
            {
                throw new InvalidDataException("Invalid application payload.");
            }
            string checksum = String.Concat(expected.Select(value => value.ToString("x2", CultureInfo.InvariantCulture)));
            string installRoot = Path.Combine(root, "versions");
            string target = Path.Combine(installRoot, ReleaseConfig.Commit + "-" + checksum.Substring(0, 12));
            string marker = ExtendedFilePath(Path.Combine(target, ".payload-sha256"));
            using (var guard = new Mutex(false, @"Local\ClonetimerWorkbench-" + ReleaseConfig.Name + "-" + checksum))
            {
                try
                {
                    try { guard.WaitOne(); }
                    catch (AbandonedMutexException) { }
                    if (File.Exists(marker) && File.ReadAllText(marker) == checksum) return target;
                    Console.WriteLine("Preparing " + ReleaseConfig.Name + " " + ReleaseConfig.Tag + "...");
                    using (var window = new PayloadStream(file, offset, size))
                    {
                        using (var sha = SHA256.Create())
                        {
                            if (!sha.ComputeHash(window).SequenceEqual(expected))
                                throw new InvalidDataException("Application payload check failed.");
                        }
                        window.Position = 0;
                        Directory.CreateDirectory(ExtendedFilePath(target));
                        using (var archive = new ZipArchive(window, ZipArchiveMode.Read, true))
                        {
                            foreach (var entry in archive.Entries)
                            {
                                string output = PayloadEntryPath(target, entry.FullName);
                                if (entry.Name.Length == 0)
                                {
                                    Directory.CreateDirectory(output);
                                    continue;
                                }
                                Directory.CreateDirectory(output.Substring(0, output.LastIndexOf('\\')));
                                using (var input = entry.Open())
                                using (var destination = new FileStream(output, FileMode.Create))
                                    input.CopyTo(destination);
                            }
                        }
                    }
                    File.WriteAllText(marker, checksum);
                    return target;
                }
                finally { guard.ReleaseMutex(); }
            }
        }
    }

    private static string ExtendedFilePath(string absolutePath)
    {
        if (absolutePath.StartsWith(@"\\?\", StringComparison.Ordinal))
            return absolutePath;
        if (absolutePath.StartsWith(@"\\", StringComparison.Ordinal))
            return @"\\?\UNC\" + absolutePath.Substring(2);
        return @"\\?\" + absolutePath;
    }

    private static string PayloadEntryPath(string target, string name)
    {
        // Extended paths bypass Win32 normalization, so validate each ZIP component first.
        var segments = name.Replace('/', '\\').TrimEnd('\\').Split('\\');
        if (segments.Any(part => part.Length == 0 || part.EndsWith(".", StringComparison.Ordinal)
            || part.EndsWith(" ", StringComparison.Ordinal) || part.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0))
            throw new InvalidDataException("Invalid path in application payload.");
        return ExtendedFilePath(Path.Combine(target, String.Join("\\", segments)));
    }

    private static string Quote(string value)
    {
        return "\"" + Regex.Replace(value, @"(\\*)(""|$)",
            match => new string('\\', 2 * match.Groups[1].Length) + (match.Groups[2].Length == 0 ? "" : "\\\"")) + "\"";
    }

    private static int Run(string install, string state, string[] args, bool openBrowser)
    {
        string exe = ReleaseConfig.PowerShell
            ? Path.Combine(Environment.SystemDirectory, "WindowsPowerShell", "v1.0", "powershell.exe")
            : Path.Combine(install, "runtime", "python.exe");
        string script = Path.Combine(install, ReleaseConfig.PowerShell ? "launch.ps1" : "launch.py");
        var arguments = (ReleaseConfig.PowerShell
            ? new[] {"-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script}
            : new[] {"-E", "-s", "-u", "-X", "utf8", script}).Concat(args);
        var info = new ProcessStartInfo(exe, String.Join(" ", arguments.Select(Quote)));
        info.UseShellExecute = false;
        info.WorkingDirectory = state;
        info.RedirectStandardOutput = info.RedirectStandardError = true;
        info.StandardOutputEncoding = info.StandardErrorEncoding = Encoding.UTF8;
        info.EnvironmentVariables["WORKBENCH_DATA"] = state;
        info.EnvironmentVariables["WORKBENCH_ORIGINAL_DIRECTORY"] = Environment.CurrentDirectory;
        info.EnvironmentVariables["PYTHONUTF8"] = "1";
        if (ReleaseConfig.PowerShell) info.EnvironmentVariables.Remove("PSModulePath");
        using (var child = new Process { StartInfo = info })
        {
            Action<string, TextWriter> forward = (line, writer) =>
            {
                if (line == null) return;
                writer.WriteLine(line);
                if (!openBrowser) return;
                var match = Address.Match(line);
                if (match.Success && Interlocked.Exchange(ref browserOpened, 1) == 0)
                {
                    try { Process.Start(new ProcessStartInfo(match.Value) { UseShellExecute = true }); }
                    catch (Exception) { Console.Error.WriteLine("Open the local address above in your browser."); }
                }
            };
            child.OutputDataReceived += (_, ev) => forward(ev.Data, Console.Out);
            child.ErrorDataReceived += (_, ev) => forward(ev.Data, Console.Error);
            child.Start();
            child.BeginOutputReadLine();
            child.BeginErrorReadLine();
            ConsoleCancelEventHandler cancel = (_, ev) => { ev.Cancel = true; };
            Console.CancelKeyPress += cancel;
            try { child.WaitForExit(); }
            finally { Console.CancelKeyPress -= cancel; }
            if (child.ExitCode != 0 && openBrowser && !Console.IsInputRedirected)
            {
                Console.Error.WriteLine("Press Enter to close.");
                Console.ReadLine();
            }
            return child.ExitCode;
        }
    }

    private sealed class PayloadStream : Stream
    {
        private readonly Stream stream;
        private readonly long start, length;
        private long position;
        public PayloadStream(Stream input, long startAt, long size) { stream = input; start = startAt; length = size; }
        public override long Length { get { return length; } }
        public override long Position { get { return position; } set { Seek(value, SeekOrigin.Begin); } }
        public override bool CanRead { get { return true; } }
        public override bool CanSeek { get { return true; } }
        public override bool CanWrite { get { return false; } }
        public override void Flush() { }
        public override int Read(byte[] buffer, int offset, int count)
        {
            stream.Position = start + position;
            int read = stream.Read(buffer, offset, (int)Math.Min(count, Math.Max(0, length - position)));
            position += read;
            return read;
        }
        public override long Seek(long offset, SeekOrigin origin)
        {
            long next = offset + (origin == SeekOrigin.Current ? position : origin == SeekOrigin.End ? length : 0);
            if (next < 0) throw new IOException("Negative payload offset.");
            return position = next;
        }
        public override void Write(byte[] buffer, int offset, int count) { throw new NotSupportedException(); }
        public override void SetLength(long value) { throw new NotSupportedException(); }
    }
}
