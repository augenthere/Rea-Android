// Frida preset: trace URL connections
Java.perform(function () {
  var URL = Java.use('java.net.URL');
  URL.openConnection.overload().implementation = function () {
    console.log('[NET] URL.openConnection: ' + this.toString());
    return this.openConnection();
  };
  console.log('[REA] Network tracing loaded');
});
