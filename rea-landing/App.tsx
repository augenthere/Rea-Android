import { GlassButton } from "./components/liquid-glass/glass-button"
import { GlassCard } from "./components/liquid-glass/glass-card"

export default function App() {
  return (
    <div className="min-h-screen bg-[#0a0e14] text-[#f0f6fc] font-sans antialiased overflow-hidden">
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
            <a href="https://github.com/augenthere/Rea-Android" className="glass-btn glass-btn-secondary">
              <span>GitHub</span>
            </a>
            <a href="https://github.com/augenthere/Rea-Android/releases" className="glass-btn glass-btn-primary">
              <span>Download</span>
            </a>
          </div>
        </div>

        <div className="max-w-2xl mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/5 border border-white/10 backdrop-blur-sm mb-4">
            <span className="text-xs font-mono text-green-400">REA Android V6</span>
            <span className="text-xs font-mono text-green-400">●</span>
            <span className="text-xs font-mono text-pink-400">Public Release</span>
          </div>
          <h1 className="text-5xl md:text-7xl font-bold text-white tracking-tight leading-tight mb-6">
            Reverse Engineer <span className="text-transparent bg-clip-text bg-gradient-to-r from-pink-400 via-purple-500 to-blue-500">Everything</span><br />
            on Android.
          </h1>
          <p className="text-lg text-gray-300 max-w-2xl mt-6 md:text-xl">
            The most complete static reverse engineering toolkit for Android devices. Analyze APKs, decompile native binaries with Ghidra, scan for vulnerabilities, extract crypto keys, and build evidence bundles — all offline, on-device, no root required.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row gap-4 justify-center">
            <GlassButton className="text-lg px-8 py-4 text-white">
              <span>Download V6</span>
            </GlassButton>
            <a href="https://github.com/augenthere/Rea-Android" className="flex items-center gap-2 px-6 py-4 border border-white/20 rounded-xl bg-white/5 backdrop-blur-sm hover:bg-white/10 hover:border-white/30 transition-all duration-300">
              <span className="text-sm font-medium text-gray-200 hover:text-white">View on GitHub</span>
            </a>
          </div>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          <div className="glass-card p-8 relative group hover:border-white/20 transition-all duration-300">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-12 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center">
                <span className="ml-2 text-white font-medium text-sm">APK Analysis</span>
              </div>
            </div>
            <p className="text-gray-400 text-sm leading-relaxed">
              Decode APK manifests, inspect classes, methods, and string resources with JADX-powered decompilation.
            </p>
          </div>
          <div className="glass-card p-8 relative">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-12 rounded-lg bg-green-500/10 border border-green-500/20 flex items-center justify-center">
                <span className="ml-2 text-white font-medium text-sm">Native Decompile</span>
              </div>
            </div>
            <p className="text-gray-400 text-sm leading-relaxed">
              Decompile native .so libraries with Ghidra 11.0 DEV headless decompiler. Get C pseudocode, exports, imports, and call graphs.
            </p>
          </div>
          <div className="glass-card p-8 relative">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-12 rounded-lg bg-purple-500/10 border border-purple-500/20 flex items-center justify-center">
                <span className="ml-2 text-white font-medium text-sm">Security Scan</span>
              </div>
            </div>
            <p className="text-gray-400 text-sm leading-relaxed">
              Scan for cleartext traffic, debuggable apps, weak network security configs, exported components, and known vulnerable libraries.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
