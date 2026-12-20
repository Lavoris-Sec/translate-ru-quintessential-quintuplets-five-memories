using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Collections.Generic;

class Feed {
    const string Url="https://raw.githubusercontent.com/Lavoris-Sec/translate-ru-quintessential-quintuplets-five-memories/distribution/";
    public class Envelope { public string payload {get;set;} public string signature {get;set;} }
    public class Info {
        public int game {get;set;} public int build {get;set;} public int schema {get;set;}
        public string version {get;set;} public string minimum {get;set;} public string notes {get;set;}
        public Dictionary<string,string> components {get;set;}
    }
    public Info data;
    byte[] body;
    static readonly Version Engine=new Version(1,0,0);
    static string Resource(string name){
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
        using(var reader=new StreamReader(stream))return reader.ReadToEnd();
    }
    public static Feed Embedded(){return Parse(Resource("candidate.json"));}
    public static Feed Parse(string text){
        var json=new JavaScriptSerializer();
        var env=json.Deserialize<Envelope>(text);
        var f=new Feed();
        f.body=Convert.FromBase64String(env.payload);
        using(var rsa=new RSACryptoServiceProvider(new CspParameters(24){Flags=CspProviderFlags.CreateEphemeralKey})){
            rsa.FromXmlString(Resource("public.xml"));
            if(!rsa.VerifyData(f.body,CryptoConfig.MapNameToOID("SHA256"),Convert.FromBase64String(env.signature)))
                throw new InvalidDataException("Подпись обновления не совпадает.");
        }
        f.data=json.Deserialize<Info>(Encoding.UTF8.GetString(f.body));
        var d=f.data;
        if(d.game!=2507620||d.build!=13840887||d.schema!=1||d.components.Count!=5||new Version(d.minimum)>Engine)
            throw new InvalidDataException("Для этого выпуска нужен новый установщик.");
        foreach(string k in new[]{"scenario","config","motion","font","image"})
            if(!Regex.IsMatch(d.components[k],@"\A[a-f0-9]{64}\z"))throw new InvalidDataException("Некорректный каталог");
        return f;
    }
    static byte[] Get(string path,bool zipped){
        var req=(HttpWebRequest)WebRequest.Create(Url+path);
        req.Timeout=15000; req.ReadWriteTimeout=20000; req.AllowAutoRedirect=false;
        req.UserAgent="FiveMemories-RU/1.0";
        req.CachePolicy=new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        using(var response=(HttpWebResponse)req.GetResponse())
        using(var input=response.GetResponseStream())
        using(var decoded=zipped?(Stream)new GZipStream(input,CompressionMode.Decompress):input)
        using(var output=new MemoryStream()){
            if(response.StatusCode!=HttpStatusCode.OK)throw new IOException("HTTP "+response.StatusCode);
            byte[] buf=new byte[65536];int n;
            while((n=decoded.Read(buf,0,buf.Length))>0){
                if(output.Length+n>(zipped?16777216:65536))throw new InvalidDataException("Слишком большой пакет");
                output.Write(buf,0,n);
            }
            return output.ToArray();
        }
    }
    public static Feed Fetch(bool beta){
        ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
        return Parse(Encoding.UTF8.GetString(Get(beta?"beta.json":"stable.json",false)));
    }
    public void Prepare(string temp,Action<string> progress,bool all=false){
        var local=Embedded().data;
        string folder=Path.Combine(temp,"incoming");
        Directory.CreateDirectory(folder);
        foreach(var pair in data.components){
            if(!all && local.components[pair.Key]==pair.Value)continue;
            progress("Получаем пакет "+pair.Key);
            string cache=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FiveMemories-RU","cache");
            string cached=Path.Combine(cache,pair.Value+".json");
            byte[] bytes=null;
            if(!all && File.Exists(cached) && new FileInfo(cached).Length<=16777216){
                var saved=File.ReadAllBytes(cached);
                using(var hash=SHA256.Create())
                    if(BitConverter.ToString(hash.ComputeHash(saved)).Replace("-","").ToLowerInvariant()==pair.Value)bytes=saved;
            }
            if(bytes==null)bytes=Get("packages/"+pair.Value+".json.gz",true);
            using(var h=SHA256.Create()){
                if(BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant()!=pair.Value)
                    throw new InvalidDataException("Не совпадает SHA-256 пакета "+pair.Key);
            }
            if(!all && !File.Exists(cached)){
                try{Directory.CreateDirectory(cache);using(var dest=File.Open(cached,FileMode.CreateNew,FileAccess.Write))dest.Write(bytes,0,bytes.Length);}
                catch(IOException){}catch(UnauthorizedAccessException){}
            }
            File.WriteAllBytes(Path.Combine(folder,pair.Value+".json"),bytes);
        }
        File.WriteAllBytes(Path.Combine(folder,"manifest.json"),body);
    }
}
