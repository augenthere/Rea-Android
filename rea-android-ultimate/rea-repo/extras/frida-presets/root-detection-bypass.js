// Frida preset: bypass common root/emulator detection
// Usage: frida -U -f <package> -l root-detection-bypass.js --no-pause
Java.perform(function () {
  var checks = ['java.io.File.exists', 'android.os.Build.MODEL', 'android.os.Build.MANUFACTURER'];
  try {
    var File = Java.use('java.io.File');
    File.exists.implementation = function () {
      var name = this.getAbsolutePath();
      if (name.indexOf('su') !== -1 || name.indexOf('magisk') !== -1 || name.indexOf('busybox') !== -1) return false;
      return this.exists();
    };
  } catch (e) {}
  try {
    var System = Java.use('java.lang.System');
    System.getProperty.overload('java.lang.String').implementation = function (k) {
      if (k === 'ro.debuggable' || k === 'ro.secure') return '0';
      return this.getProperty(k);
    };
  } catch (e) {}
  console.log('[REA] Root detection bypass loaded');
});
