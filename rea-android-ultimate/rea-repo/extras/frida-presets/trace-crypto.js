// Frida preset: trace common crypto APIs
Java.perform(function () {
  var Cipher = Java.use('javax.crypto.Cipher');
  Cipher.getInstance.overload('java.lang.String').implementation = function (algo) {
    console.log('[CRYPTO] Cipher.getInstance: ' + algo);
    return this.getInstance(algo);
  };
  var Mac = Java.use('javax.crypto.Mac');
  Mac.getInstance.overload('java.lang.String').implementation = function (algo) {
    console.log('[CRYPTO] Mac.getInstance: ' + algo);
    return this.getInstance(algo);
  };
  console.log('[REA] Crypto tracing loaded');
});
