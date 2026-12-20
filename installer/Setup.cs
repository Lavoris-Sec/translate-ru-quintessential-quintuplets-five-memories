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

class Setup : Form {
    const long GiB=1073741824L;
    static readonly string Exe=Assembly.GetExecutingAssembly().Location;
    static string Log;
    static readonly object Sync=new object();
    readonly TextBox game=new TextBox(), workspace=new TextBox();
    readonly Button install=new Button(), restore=new Button(), find=new Button(), browse=new Button();
    readonly Label state=new Label();
    readonly ProgressBar busy=new ProgressBar();
    bool running;
    Feed remote;
    readonly CheckBox beta=new CheckBox();
    readonly Button details=new Button();
    int requestNo;
    string Installed(){
        if(!IsGame(game.Text))return "";
        try {
            var dir=Path.GetFullPath(Path.Combine(game.Text,@"..\.."));
            foreach(var b in Directory.GetDirectories(dir,"goto02-original-*").OrderByDescending(x=>x)){
                if(!File.Exists(Path.Combine(b,"installed.json"))||File.Exists(Path.Combine(b,"restored.json")))continue;
                var doc=new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(b,"prepared.json")));
                var plan=(Dictionary<string,object>)doc["plan"];
                return plan.ContainsKey("version")?new Version((string)plan["version"]).ToString():"ранняя";
            }
        } catch(Exception){}
        return "";
    }
    async void RefreshChannel(){
        int ticket=++requestNo;
        bool preview=beta.Checked;
        remote=null;
        install.Enabled=details.Enabled=false;
        state.Text="Проверяем обновления на GitHub…";
        var local=Installed();
        try{
            var info=await Task.Run(()=>Feed.Fetch(preview));
            if(ticket!=requestNo||IsDisposed)return;
            remote=info;
            state.Text=(preview?"Beta":"Stable")+" "+info.data.version+"  •  "+
                (local==""?"Готово к установке":"Установлено "+local);
            install.Text=local==""?"Установить перевод":local==info.data.version?"Проверить файлы":"Обновить перевод";
            details.Enabled=true;
        }catch(Exception e){
            if(ticket!=requestNo||IsDisposed)return;
            Append(e.Message);
            state.Text=(e is InvalidDataException?e.Message:"Нет доступного выпуска. Встроенная версия "+Feed.Embedded().data.version+" доступна офлайн.");
            install.Text="Встроенная версия";
        }finally{
            if(ticket==requestNo&&!IsDisposed&&!running)install.Enabled=true;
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
    void Add(Control c,string text,int x,int y,int w,int h) {
        c.Text=text;c.SetBounds(x,y,w,h);Controls.Add(c);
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
    Setup() {
        Text="Five Memories • Русский перевод";Font=new Font("Segoe UI",10);
        StartPosition=FormStartPosition.CenterScreen;ClientSize=new Size(650,486);
        FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;AutoScaleMode=AutoScaleMode.Dpi;
        BackColor=Color.White;
        Add(new Label{Font=new Font("Segoe UI",18,FontStyle.Bold)},"Five Memories Spent With You",24,18,600,42);
        Add(new Label(),"Русский перевод  •  Steam  •  Сборка 13840887  •  Lavoris-Sec",27,65,608,28);
        Add(new Label(),"Папка игры",26,105,580,22);
        Add(game,Discover(),27,130,482,29);Add(find,"Обзор…",519,128,103,30);
        Add(new Label(),"Здесь будет создана временная подпапка для сборки",26,174,590,24);
        Add(workspace,AutoWork(game.Text,false),27,201,482,28);Add(browse,"Изменить",519,199,103,30);
        game.ReadOnly=workspace.ReadOnly=true;
        find.Click+=(s,e)=>SelectPath(game);browse.Click+=(s,e)=>SelectPath(workspace);
        Add(state,game.Text==""?"Игра не найдена. Нажмите «Обзор…».":"SHA-256 проверен. Резервная копия останется в steamapps.",27,250,592,46);
        Add(beta,"Канал Beta",27,294,168,28);Add(details,"Что изменилось?",405,291,218,32);
        details.Enabled=false;install.Enabled=false;
        beta.CheckedChanged+=(s,e)=>RefreshChannel();
        details.Click+=(s,e)=>{if(remote!=null)MessageBox.Show(this,remote.data.notes,"Версия "+remote.data.version);};
        Shown+=(s,e)=>RefreshChannel();
        Add(busy,"",28,353,593,9);
        Add(install,"Установить перевод",27,383,265,46);Add(restore,"Вернуть оригиналы",308,383,215,46);
        install.BackColor=Color.FromArgb(72,52,146);install.ForeColor=Color.White;install.FlatStyle=FlatStyle.Flat;
        Add(new Label(),"Перед установкой закройте игру. Сохранения не меняются.",26,441,610,26);
        install.Click+=(s,e)=>Start(false);restore.Click+=(s,e)=>Start(true);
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
        running=true;++requestNo;beta.Enabled=details.Enabled=false;busy.Style=ProgressBarStyle.Marquee;
        install.Enabled=restore.Enabled=find.Enabled=browse.Enabled=false;
        try{
            await Task.Run(()=>Run(undo?"restore":"install",target,parent,
                msg=>BeginInvoke((Action)(()=>state.Text=msg)),selected));
            state.Text=undo?"Оригиналы восстановлены.":"Перевод установлен. Запустите игру через Steam на английском языке.";
            MessageBox.Show(this,state.Text,Text);
        }catch(Exception e){state.Text="Операция не завершена.";MessageBox.Show(this,e.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Error);}
        finally{running=false;beta.Enabled=restore.Enabled=find.Enabled=browse.Enabled=true;busy.Style=ProgressBarStyle.Blocks;RefreshChannel();}
    }
    [STAThread] static int Main(string[] args) {
        bool test=args.Length>0;
        Log=Path.Combine(Path.GetTempPath(),"FiveMemories-RU-"+Guid.NewGuid().ToString("N")+".log");
        try {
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
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new Setup());
            }
            return 0;
        }catch(Exception e){
            if(test){Console.Error.WriteLine(e);Append(e.ToString());}
            else MessageBox.Show(e.Message,"Five Memories",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
