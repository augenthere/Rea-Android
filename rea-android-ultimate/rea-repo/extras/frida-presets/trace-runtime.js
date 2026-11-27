// Frida preset: unified runtime tracer (crypto, network, file, JNI)
// Usage: frida -U -f <package> -l trace-runtime.js --no-pause 2>&1 | tee trace.jsonl
Java.perform(function () {
  function log(obj) { console.log(JSON.stringify(obj)); }
  // Crypto
  try {
    var Cipher = Java.use('javax.crypto.Cipher');
    Cipher.getInstance.overload('java.lang.String').implementation = function (a) {
      log({type:'crypto',api:'Cipher.getInstance',algo:a}); return this.getInstance(a);
    };
  } catch(e){}
  // Network
  try {
    var URL = Java.use('java.net.URL');
    URL.openConnection.overload().implementation = function () {
      log({type:'network',api:'URL.openConnection',url:this.toString()}); return this.openConnection();
    };
  } catch(e){}
  // File
  try {
    var File = Java.use('java.io.File');
    File.$init.overload('java.lang.String').implementation = function (p) {
      log({type:'file',api:'File',path:p}); return this.$init(p);
    };
  } catch(e){}
  // JNI
  try {
    var Runtime = Java.use('java.lang.Runtime');
    Runtime.loadLibrary.overload('java.lang.String').implementation = function (n) {
      log({type:'jni',api:'loadLibrary',name:n}); return this.loadLibrary(n);
    };
  } catch(e){}
  console.log(JSON.stringify({type:'info',msg:'runtime tracer loaded'}));
});
