using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Diagnostics;
class Entry {
 static string Arg(string s){if(s.Contains("\"") || s.Contains("\r") || s.Contains("\n"))throw new ArgumentException("Invalid path.");return "\""+s.TrimEnd('\\')+"\"";}
 static int Main(string[] a){
  try{
   var tag="Five Memories RU - text, Oki subtitles and Humming spacing preview (no UI graphics)";
   if(a.Length==1 && a[0]=="--version"){Console.WriteLine(tag);return 0;}
   Console.WriteLine(tag);
   var area=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Goto02-RU-Preview",Guid.NewGuid().ToString("N"));
   Directory.CreateDirectory(area);
   var zip=Path.Combine(area,"payload.zip");
   using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
   using(var output=File.Open(zip,FileMode.CreateNew)){if(input==null)throw new IOException("Missing data");input.CopyTo(output);}
   var payload=Path.Combine(area,"payload");
   ZipFile.ExtractToDirectory(zip,payload);
   if(a.Length==1 && a[0]=="--extract-only"){Console.WriteLine(payload);return 0;}
   Console.WriteLine("Type I to install text/subtitles/Humming spacing or R to restore a backup from this installer:");
   var mode=(Console.ReadLine()??"").Trim().ToUpperInvariant();
   if(mode!="I"&&mode!="R")return 2;
   Console.WriteLine("Steam game folder:");var game=(Console.ReadLine()??"").Trim().Trim('"');
   if(game.Length==0)return 2;
   ProcessStartInfo psi;
   if(mode=="I"){
    Console.WriteLine("FreeMote toolkit folder:");var tools=(Console.ReadLine()??"").Trim().Trim('"');
    if(tools.Length==0)return 2;
    psi=new ProcessStartInfo("pwsh.exe","-NoProfile -File "+Arg(Path.Combine(payload,"Preview.ps1"))+" -GameDirectory "+Arg(game)+" -FreeMoteDirectory "+Arg(tools));
   }else{
    Console.WriteLine("Existing verified installer backup folder:");var backup=(Console.ReadLine()??"").Trim().Trim('"');
    if(backup.Length==0)return 2;
    psi=new ProcessStartInfo("python.exe","-B "+Arg(Path.Combine(payload,"scripts","Apply-Goto02Release.py"))+" restore "+Arg(game)+" "+Arg(backup)+" "+Arg(Path.Combine(area,"before-restore")));
   }
   psi.UseShellExecute=false;
   using(var proc=Process.Start(psi)){proc.WaitForExit();Console.WriteLine("Exit code "+proc.ExitCode+". Press Enter to close.");Console.ReadLine();return proc.ExitCode;}
  }catch(Exception e){Console.Error.WriteLine(e.Message);Console.ReadLine();return 1;}
 }
}
