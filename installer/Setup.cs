using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Drawing;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Threading;
using System.Threading.Tasks;

[assembly: AssemblyTitle("Five Memories • Русский перевод")]
[assembly: AssemblyCompany("Lavoris-Sec")]
[assembly: AssemblyVersion("1.0.0.0")]

class Setup : InstallerWindow {
    const long GiB=1073741824L;
    static readonly string Exe=Assembly.GetExecutingAssembly().Location;
    static string Log;
    static readonly object Sync=new object();
    bool running;
    Feed remote;
    class Plan {
        public Dictionary<string,string> before {get;set;}
        public Dictionary<string,string> after {get;set;}
        public string version {get;set;}
    }
    class Manifest {
        public string target {get;set;}
        public Plan plan {get;set;}
    }
    static Plan Lookup(string path,out string backup) {
        backup=null;
        if(!IsGame(path))return null;
        string root=Path.GetFullPath(Path.Combine(path,@"..\.."));
        foreach(var dir in Directory.GetDirectories(root,"goto02-original-*").OrderByDescending(x=>x)){
            if(!File.Exists(Path.Combine(dir,"installed.json"))||File.Exists(Path.Combine(dir,"restored.json")))continue;
            var doc=new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<Manifest>(
                File.ReadAllText(Path.Combine(dir,"prepared.json")));
            if(!String.Equals(doc.target,Path.Combine(path,"windata"),StringComparison.OrdinalIgnoreCase))continue;
            backup=dir;
            return doc.plan;
        }
        return null;
    }
    string Installed(){
        try{
            string backup;
            var plan=Lookup(game.Text,out backup);
            return plan==null?"":plan.version??"ранняя";
        }catch(Exception e){Append(e.Message);return "не определено";}
    }
    static string VerifyFiles(string path,Action<string> progress) {
        if(!IsGame(path))throw new Exception("Выберите папку игры через «Обзор...».");
        string backup;
        var plan=Lookup(path,out backup);
        var errors=new List<string>();
        int count=0;
        foreach(var stem in new[]{"scenario","config","font","motion","image"})
        foreach(var suffix in new[]{"_info.psb.m","_body.bin"}){
            string name=stem+suffix;
            foreach(bool original in new[]{false,true}){
                if(original && plan==null)continue;
                var file=Path.Combine(original?backup:Path.Combine(path,"windata"),name);
                progress((original?"Оригиналы":"Игра")+"  •  "+(++count)+" из "+(plan==null?10:20)+"  •  "+name);
                try {
                    if(!File.Exists(file)||new FileInfo(file).Length==0)errors.Add("Нет файла или он пуст: "+file);
                    else if(plan!=null){
                        string key;
                        if(!(original?plan.before:plan.after).TryGetValue(name,out key)||
                           !String.Equals(Hash(file),key,StringComparison.OrdinalIgnoreCase))errors.Add("SHA-256 не совпадает: "+file);
                    }
                }catch(IOException e){errors.Add(e.Message);}
            }
        }
        if(errors.Count!=0)throw new IOException(String.Join(Environment.NewLine,errors));
        return plan==null?"Найдены все 10 файлов. Без резерва проверено только наличие и размер.":
            "Все 10 файлов игры и 10 резервных копий совпадают с контрольными суммами.";
    }
    static string Diagnose(string path,string parent){
        var report=new List<string>();
        var manifest=File.ReadAllText(Path.GetFullPath(Path.Combine(path,@"..\..\appmanifest_2507620.acf")));
        var build=Regex.Match(manifest,"\"buildid\"\\s+\"(\\d+)\"",RegexOptions.IgnoreCase).Groups[1].Value;
        report.Add(build=="13840887"?"Сборка Steam 13840887 подходит.":"Проверьте сборку Steam. Нужна 13840887, найдена "+build+".");
        report.Add(Process.GetProcessesByName("5toubun2_steam").Length==0?"Игра закрыта.":"Перед установкой закройте игру.");
        if(!Directory.Exists(parent))report.Add("Рабочая папка не найдена.");
        else{
            var dest=new DriveInfo(Path.GetPathRoot(path));
            var scratch=new DriveInfo(Path.GetPathRoot(parent));
            report.Add(dest.AvailableFreeSpace>=6*GiB && scratch.AvailableFreeSpace>=(dest.Name==scratch.Name?32:26)*GiB?
                "Места для сборки достаточно.":"Недостаточно места для сборки.");
        }
        return String.Join(Environment.NewLine,report);
    }
    async void TestFiles(bool full){
        if(running)return;
        string path=game.Text,parent=workspace.Text;
        bool allowed=install.Enabled;
        running=true;Working(true);
        hint.Text="Сверяем файлы без запуска игры и замены архивов.";
        try {
            string result=await Task.Run(()=>VerifyFiles(path,msg=>BeginInvoke((Action)(()=>state.Text=msg))));
            hint.Text=result;
            if(full)result+=Environment.NewLine+Diagnose(path,parent);
            Append(result);
            if(full)MessageBox.Show(this,result,"Диагностика",MessageBoxButtons.OK,MessageBoxIcon.Information);
        }catch(Exception e){
            Append(e.ToString());hint.Text="Проверка не пройдена. Подробности в журнале.";
            MessageBox.Show(this,e.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Error);
        }finally{state.Text=Summary();running=false;Working(false);install.Enabled=allowed;}
    }
    bool embedded;
    string Summary(){
        string local=Installed();
        return (embedded?"Встроенная версия":beta.Checked?"Beta":"Stable")+" "+remote.data.version+"  •  "+
            (!IsGame(game.Text)?"Укажите папку игры":local==""?"Установка не найдена":"Установлено "+local);
    }
    async void RefreshChannel(){
        if(running)return;
        running=true;Working(true);
        bool preview=beta.Checked;
        state.Text="Проверяем обновления на GitHub...";
        hint.Text="";
        try{
            remote=await Task.Run(()=>Feed.Fetch(preview));
            embedded=false;
            hint.Text="Подпись проверена. Перед установкой закройте игру.";
        }catch(Exception e){
            Append(e.ToString());
            embedded=true;
            remote=Feed.Embedded();
            var web=e as System.Net.WebException;
            var response=web==null?null:web.Response as System.Net.HttpWebResponse;
            hint.Text=response!=null && response.StatusCode==System.Net.HttpStatusCode.NotFound?
                "Выпуск "+(preview?"Beta":"Stable")+" не найден. Доступна встроенная версия.":
                e is InvalidDataException?e.Message:"Канал недоступен. Можно использовать встроенную версию.";
        }finally{running=false;Working(false);}
        state.Text=Summary();
        var local=Installed();
        install.Text=local==""?"Установить перевод":local==remote.data.version?"Проверить файлы":"Обновить перевод";
        Version v;
        if(embedded && Version.TryParse(local,out v) && v>new Version(remote.data.version)){
            install.Enabled=false;
            hint.Text="Установленная версия новее встроенной. Проверьте подключение.";
        }
    }
    static string Hash(string file) {
        using(var sha=SHA256.Create())
        using(var input=File.OpenRead(file))
            return BitConverter.ToString(sha.ComputeHash(input)).Replace("-","").ToLowerInvariant();
    }
    static void Check() {
        string side=Exe+".sha256";
        if(!File.Exists(side)) throw new Exception("Положите рядом с программой файл "+Path.GetFileName(side));
        var match=Regex.Match(File.ReadAllText(side).Trim(),@"\A([a-fA-F0-9]{64})(?:[ \t]+[^\r\n]+)?\z");
        if(!match.Success || !String.Equals(match.Groups[1].Value,Hash(Exe),StringComparison.OrdinalIgnoreCase))
            throw new Exception("Контрольная сумма не совпала. Загрузите оба файла из одного выпуска.");
    }
    static bool IsGame(string path) {
        return File.Exists(Path.Combine(path,"5toubun2_steam.exe")) &&
               File.Exists(Path.Combine(path,@"windata\scenario_info.psb.m")) &&
               File.Exists(Path.GetFullPath(Path.Combine(path,@"..\..\appmanifest_2507620.acf")));
    }
    static IEnumerable<DriveInfo> Drives() {
        return DriveInfo.GetDrives().Where(d=>d.DriveType==DriveType.Fixed && d.IsReady);
    }
    static string Discover() {
        var roots=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(string key in new[]{@"HKEY_CURRENT_USER\Software\Valve\Steam",@"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam",@"HKEY_LOCAL_MACHINE\SOFTWARE\Valve\Steam"}) {
            try {
                string val=Registry.GetValue(key,key.StartsWith("HKEY_CURRENT")?"SteamPath":"InstallPath",null) as string;
                if(!String.IsNullOrWhiteSpace(val)) roots.Add(val);
            } catch(UnauthorizedAccessException) {}
        }
        roots.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam"));
        foreach(var drive in Drives()) foreach(string dir in new[]{"Steam","SteamLibrary"}) roots.Add(Path.Combine(drive.Name,dir));
        foreach(var root in roots.ToArray()) {
            try {
                var file=Path.Combine(root,@"steamapps\libraryfolders.vdf");
                if(!File.Exists(file)) continue;
                foreach(Match m in Regex.Matches(File.ReadAllText(file),"\"path\"\\s+\"([^\"]+)\"",RegexOptions.IgnoreCase)) {
                    string p=m.Groups[1].Value.Replace(@"\\",@"\");
                    if(Regex.IsMatch(p,@"^[A-Za-z]:\\"))roots.Add(p);
                }
            } catch(IOException) {} catch(UnauthorizedAccessException) {}
        }
        foreach(var root in roots) {
            var p=Path.GetFullPath(Path.Combine(root,@"steamapps\common\goto02"));
            if(IsGame(p))return p;
        }
        return "";
    }
    static string AutoWork(string target,bool undo) {
        var paths=new List<string>();
        string gameDrive=Path.GetPathRoot(target);
        if(!String.IsNullOrEmpty(target))paths.Add(Path.GetFullPath(Path.Combine(target,@"..\..")));
        paths.Add(Path.GetTempPath());
        paths.Add(Path.GetDirectoryName(Exe));
        foreach(var drive in Drives().OrderByDescending(d=>d.AvailableFreeSpace))paths.Add(drive.Name);
        foreach(var p in paths) {
            try {
                if(String.IsNullOrWhiteSpace(p) || p.Length>100 || !Directory.Exists(p))continue;
                var d=new DriveInfo(Path.GetPathRoot(p));
                if(d.DriveType!=DriveType.Fixed || d.DriveFormat!="NTFS")continue;
                if(d.AvailableFreeSpace < (undo?2:(String.Equals(d.Name,gameDrive,StringComparison.OrdinalIgnoreCase)?32:26))*GiB)continue;
                using(new FileStream(Path.Combine(p,".qq-"+Guid.NewGuid().ToString("N")),FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose)){}
                return p;
            }catch(IOException){}catch(UnauthorizedAccessException){}
        }
        return "";
    }
    static void Append(string line) {
        lock(Sync)File.AppendAllText(Log,line+Environment.NewLine,new UTF8Encoding(false));
    }
    static void Run(string mode,string target,string parent,Action<string> progress,Feed feed=null) {
        if(!IsGame(target))throw new Exception("Выберите папку steamapps\\common\\goto02.");
        if(Process.GetProcessesByName("5toubun2_steam").Length!=0)throw new Exception("Закройте игру перед заменой файлов.");
        if(String.IsNullOrEmpty(parent)||!Directory.Exists(parent))throw new Exception("Выберите диск с достаточным местом для сборки.");
        if(mode=="install") {
            var drive=new DriveInfo(Path.GetPathRoot(target));
            var scratch=new DriveInfo(Path.GetPathRoot(parent));
            if(drive.AvailableFreeSpace<6*GiB || scratch.AvailableFreeSpace<(drive.Name==scratch.Name?32:26)*GiB)
                throw new Exception("Нужно 32 ГиБ на одном диске или 26 ГиБ для сборки и 6 ГиБ на диске игры.");
        }
        string temp=Path.Combine(parent,"QQ-RU-"+Guid.NewGuid().ToString("N").Substring(0,16));
        if(Directory.Exists(temp)) throw new IOException("Рабочий каталог уже существует.");
        Directory.CreateDirectory(temp);
        try {
            progress("Распаковываем компоненты установщика");
            using(var src=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
            using(var zip=new ZipArchive(src,ZipArchiveMode.Read))zip.ExtractToDirectory(temp);
            if(mode=="install" && feed!=null)feed.Prepare(temp,progress);
            var psi=new ProcessStartInfo(Path.Combine(temp,@"runtime\python.exe"),
                "-B -u scripts\\Portable.py "+mode+" \""+target.TrimEnd('\\')+"\"");
            psi.WorkingDirectory=temp;
            psi.CreateNoWindow=true;psi.UseShellExecute=false;
            psi.RedirectStandardOutput=true;psi.RedirectStandardError=true;
            psi.StandardOutputEncoding=psi.StandardErrorEncoding=Encoding.UTF8;
            var env=psi.EnvironmentVariables;
            foreach(string k in env.Keys.Cast<string>().ToArray())
                if(k.StartsWith("PYTHON",StringComparison.OrdinalIgnoreCase)||k.StartsWith("PIP_",StringComparison.OrdinalIgnoreCase) || k=="PSModulePath" || k=="VIRTUAL_ENV") env.Remove(k);
            env["PYTHONUTF8"]="1";env["PYTHONNOUSERSITE"]="1";env["PYTHONDONTWRITEBYTECODE"]="1";
            env["TEMP"]=env["TMP"]=temp;
            env["POWERSHELL_TELEMETRY_OPTOUT"]="1";env["POWERSHELL_UPDATECHECK"]="Off";
            env["PATH"]=Path.Combine(temp,"runtime")+";"+Path.Combine(temp,@"tools\ps")+";"+Environment.SystemDirectory+";"+Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            string last="";
            using(var process=new Process()) {
                process.StartInfo=psi;
                DataReceivedEventHandler handler=(sender,e)=>{
                    if(e.Data==null)return;
                    Append(e.Data);
                    if(e.Data.StartsWith(">> ")){last=e.Data.Substring(3);progress(last);}
                    else if(e.Data.EndsWith("_en: verified"))progress("Проверяем изображения • "+e.Data.Split(':')[0]);
                    else if(e.Data.StartsWith("oki:"))progress("Собираем субтитры и руководство");
                };
                process.OutputDataReceived+=handler;process.ErrorDataReceived+=handler;
                process.Start();process.BeginOutputReadLine();process.BeginErrorReadLine();process.WaitForExit();
                if(process.ExitCode!=0)throw new Exception("Операция прервана. "+last+"\nЖурнал: "+Log);
            }
        }finally{
            try{Directory.Delete(temp,true);}catch(Exception ex){Append("Очистите временную папку "+temp+" "+ex.Message);}
        }
    }
    void SelectPath(TextBox box) {
        using(var d=new FolderBrowserDialog()){
            d.Description=box==game?"Укажите каталог goto02":"Укажите папку для временных файлов";
            d.SelectedPath=box.Text;d.ShowNewFolderButton=box!=game;
            if(d.ShowDialog()==DialogResult.OK) {
                box.Text=d.SelectedPath;
                if(box==game){workspace.Text=AutoWork(game.Text,false);RefreshChannel();}
            }
        }
    }
    Setup() : base(false,Exe) {
        Feed.Embedded();
        game.Text=Discover();
        workspace.Text=AutoWork(game.Text,false);
        find.Click+=(s,e)=>SelectPath(game);
        browse.Click+=(s,e)=>SelectPath(workspace);
        beta.CheckedChanged+=(s,e)=>RefreshChannel();
        refreshButton.Click+=(s,e)=>RefreshChannel();
        details.Click+=(s,e)=>MessageBox.Show(this,remote.data.notes,"Версия "+remote.data.version);
        diagnose.Click+=(s,e)=>TestFiles(true);
        logs.Click+=(s,e)=>{
            try{Process.Start(Path.GetDirectoryName(Log));}
            catch(Exception ex){MessageBox.Show(this,ex.Message);}
        };
        Shown+=(s,e)=>RefreshChannel();
        install.Click+=(s,e)=>{
            if(Installed()==remote.data.version)TestFiles(false);
            else Start(false);
        };
        restore.Click+=(s,e)=>Start(true);
        FormClosing+=(s,e)=>{if(running)e.Cancel=true;};
    }
    async void Start(bool undo) {
        if(running)return;
        string target=game.Text,parent=workspace.Text;
        if(!IsGame(target)){MessageBox.Show("Укажите папку игры через «Обзор…».");return;}
        if(undo)parent=AutoWork(target,true);
        Feed selected=undo?null:remote;
        string changes=selected==null?"":"Версия "+selected.data.version+"\n"+selected.data.notes+"\n\n";
        Version previous;
        if(selected!=null && Version.TryParse(Installed(),out previous) && previous>new Version(selected.data.version))
            changes="Возврат с версии "+previous+" на более раннюю.\n"+changes;
        if(MessageBox.Show(changes+(undo?"Вернуть оригиналы":"Установить перевод")+" в папку\n"+target+"?",Text,MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
        running=true;Working(true);
        hint.Text="Не запускайте игру до завершения операции.";
        try{
            await Task.Run(()=>Run(undo?"restore":"install",target,parent,
                msg=>BeginInvoke((Action)(()=>state.Text=msg)),selected));
            state.Text=undo?"Оригиналы восстановлены.":"Перевод установлен. Запустите игру через Steam на английском языке.";
            MessageBox.Show(this,state.Text,Text);
        }catch(Exception e){state.Text="Операция не завершена.";MessageBox.Show(this,e.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Error);}
        finally{running=false;Working(false);RefreshChannel();}
    }
    [STAThread] static int Main(string[] args) {
        bool test=args.Length>0;
        var logsDir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FiveMemories-RU","logs");
        Log=Path.Combine(logsDir,"Setup-"+DateTime.Now.ToString("yyyyMMdd-HHmmss")+".log");
        try {
            Directory.CreateDirectory(logsDir);
            Check();
            if(test){
                if(args.Length==1 && args[0]=="--check-beta"){
                    var temp=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"QQ-check-"+Guid.NewGuid().ToString("N")));
                    try{
                        var feed=Feed.Fetch(true);
                        feed.Prepare(temp.FullName,Console.WriteLine,true);
                        Console.WriteLine("Verified Beta "+feed.data.version);
                    }finally{temp.Delete(true);}
                    return 0;
                }
                if(args.Length==1 && args[0]=="--check"){
                    Console.WriteLine(Feed.Embedded().data.version);
                    var game=Discover();Console.WriteLine(game);Console.WriteLine(AutoWork(game,false));return IsGame(game)?0:2;
                }
                if(args.Length!=2||args[0]!="--fixture")return 2;
                var dir=Path.GetFullPath(args[1]);
                var fake=Path.Combine(dir,@"steamapps\common\goto02");
                if(!File.Exists(Path.Combine(dir,"fixture.marker"))||new FileInfo(Path.Combine(fake,"5toubun2_steam.exe")).Length!=0)return 3;
                Log=Path.Combine(dir,"test.log");
                Run("install",fake,dir,Console.WriteLine);Run("restore",fake,dir,Console.WriteLine);
                Append("PASS");return 0;
            }
            bool first;
            using(var mutex=new Mutex(true,@"Local\FiveMemoriesRUSetup",out first)){
                if(!first)throw new Exception("Установщик уже открыт.");
                InstallerWindow.InitializeDisplay(false);
                Application.Run(new Setup());
            }
            return 0;
        }catch(Exception e){
            if(test){Console.Error.WriteLine(e);if(Directory.Exists(logsDir))Append(e.ToString());}
            else MessageBox.Show(e.Message,"Five Memories",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
