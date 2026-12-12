export default function App() {
  return (
    <div className="min-h-screen bg-[#0a0e14] text-[#f0f6fc] font-sans antialiased overflow-hidden">
      {/* SVG filter for liquid glass refraction */}
      <svg className="absolute w-0 h-0" aria-hidden="true" focusable="false">
        <filter id="liquid-glass-filter" x="-20%" y="-20%" width="140%" height="140%" colorInterpolationFilters="sRGB">
          <feTurbulence type="fractalNoise" baseFrequency="0.008" numOctaves="2" seed="7" result="noise">
            <animate attributeName="baseFrequency" dur="7s" values="0.008;0.0132;0.008" repeatCount="indefinite" />
          </feTurbulence>
          <feDisplacementMap in="SourceGraphic" in2="noise" scale="18" xChannelSelector="R" yChannelSelector="G" />
        </filter>
      </svg>

      <div className="relative z-0 overflow-hidden">
        <div className="absolute top-0 left-[20%] w-[96px] h-[96px] rounded-full bg-blue-900/20 blur-[100px]"></div>
        <div className="absolute bottom-[20%] left-[60%] w-[96px] h-[96px] rounded-full bg-purple-500/20 blur-[100px]"></div>
        <div className="absolute bottom-[10%] left-[10%] w-[80px] h-[80px] rounded-full bg-pink-500/20 blur-[100px]"></div>
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 py-24 md:px-8 lg:px-12 py-32">
        <div className="flex items-center justify-between mb-16">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-pink-500/20 border border-pink-500/30 flex items-center justify-center">
              <span className="text-xs font-bold text-pink-400">REA</span>
            </div>
            <span className="font-bold text-2xl text-white">REA Android</span>
          </div>
          <div className="flex items-center gap-4">
            <a href="https://github.com/augenthere/Rea-Android" className="liquid-glass liquid-glass--sm">
              <span className="liquid-glass__refraction" aria-hidden="true"></span>
              <span className="liquid-glass__content">GitHub</span>
            </a>
            <a href="https://github.com/augenthere/Rea-Android/releases" className="liquid-glass liquid-glass--sm liquid-glass--primary">
              <span className="liquid-glass__refraction" aria-hidden="true"></span>
              <span className="liquid-glass__content">Download</span>
            </a>
          </div>
        </div>

        <div className="max-w-2xl mb-16">
          <h1 className="text-5xl md:text-7xl font-bold mb-6 leading-tight">
            Reverse Engineer<br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-pink-400 to-purple-500">Everything</span><br />
            on Android.
          </h1>
          <p className="text-lg text-gray-400 mb-8 leading-relaxed">
            The most complete static reverse engineering toolkit for Android devices. Analyze APKs, decompile native binaries with Ghidra, scan for vulnerabilities, extract crypto keys, and build evidence bundles — all offline, on-device, no root required.
          </p>
          <div className="flex flex-col sm:flex-row gap-4">
            <a href="https://github.com/augenthere/Rea-Android/releases" className="liquid-glass liquid-glass--lg liquid-glass--primary">
              <span className="liquid-glass__refraction" aria-hidden="true"></span>
              <span className="liquid-glass__content">Download V6</span>
            </a>
            <a href="https://github.com/augenthere/Rea-Android" className="liquid-glass liquid-glass--lg liquid-glass--outline">
              <span className="liquid-glass__refraction" aria-hidden="true"></span>
              <span className="liquid-glass__content">View on GitHub</span>
            </a>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-16">
          {[
            { title: 'APK Analysis', desc: 'Decode APK manifests, inspect classes, methods, and string resources with JADX-powered decompilation.', color: 'blue' },
            { title: 'Native Decompile', desc: 'Decompile native .so libraries with Ghidra 11.0 DEV headless decompiler. Get C pseudocode, exports, imports, and call graphs.', color: 'green' },
            { title: 'Security Scan', desc: 'Scan for cleartext traffic, debuggable apps, weak network security configs, exported components, and known vulnerable libraries.', color: 'red' },
            { title: 'Crypto Extract', desc: 'Extract AES, RSA, SHA256, HMAC keys, URLs, IPs, hardcoded passwords, and API keys from decompiled native code.', color: 'yellow' },
            { title: 'JNI Bridge', desc: 'Reconstruct Java↔native call chains from RegisterNatives calls and smali declarations. Map Java methods to native implementations.', color: 'purple' },
            { title: 'Evidence Report', desc: 'Generate HTML evidence bundles combining REA analysis, Ghidra decompilation, rizin findings, and security scan results.', color: 'cyan' },
          ].map((item) => (
            <div key={item.title} className="liquid-glass">
              <span className="liquid-glass__refraction" aria-hidden="true"></span>
              <div className="liquid-glass__content">
                <div className={`w-10 h-10 rounded-lg bg-${item.color}-500/10 border border-${item.color}-500/20 flex items-center justify-center mb-4`}>
                  <span className={`text-${item.color}-400 font-bold text-sm`}>{item.title.charAt(0)}</span>
                </div>
                <h3 className="text-white font-semibold mb-2">{item.title}</h3>
                <p className="text-gray-400 text-sm leading-relaxed">{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
