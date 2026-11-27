// Frida preset: bypass common Android SSL pinning implementations
// Usage: frida -U -f <package> -l ssl-pinning-bypass.js --no-pause
Java.perform(function () {
  try {
    var TrustManagerImpl = Java.use('com.android.org.conscrypt.TrustManagerImpl');
    TrustManagerImpl.checkTrustedRecursive.implementation = function () { return []; };
  } catch (e) {}
  try {
    var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
    var SSLContext = Java.use('javax.net.ssl.SSLContext');
    var TrustManager = Java.registerClass({
      name: 'com.rea.TrustManager',
      implements: [X509TrustManager],
      methods: {
        checkClientTrusted: function () {},
        checkServerTrusted: function () {},
        getAcceptedIssuers: function () { return []; }
      }
    });
    var tm = TrustManager.$new();
    var ctx = SSLContext.getInstance('TLS');
    ctx.init(null, [tm], null);
    SSLContext.getDefault.implementation = function () { return ctx; };
  } catch (e) {}
  console.log('[REA] SSL pinning bypass loaded');
});
