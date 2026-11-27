import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.address.*;
import ghidra.app.plugin.analyzer.*;
import ghidra.app.util.importer.*;
import ghidra.app.util.importer.elf.*;
import ghidra.app.util.analysis.*;
import ghidra.program.model.lang.*;
import ghidra.program.model.mem.*;
import java.io.*;
import java.util.*;

public class ExportAllDecompiledSafe extends GhidraScript {
    public void run() throws Exception {
        String[] args = getScriptArgs();
        String outFile = (args.length > 0) ? args[0] : "/tmp/decompiled.txt";
        PrintWriter pw = new PrintWriter(new FileWriter(outFile));
        
        // Skip problematic analyzers
        String[] skipAnalyzers = {"GccExceptionAnalyzer"};
        
        // Get all available analyzers
        Analyzer[] analyzers = getAnalyzers();
        List<Analyzer> toRun = new ArrayList<>();
        for (Analyzer a : analyzers) {
            boolean skip = false;
            for (String s : skipAnalyzers) {
                if (a.getName().contains(s)) {
                    skip = true;
                    break;
                }
            }
            if (!skip) {
                toRun.add(a);
            }
        }
        
        print("Running " + toRun.size() + " analyzers (skipped " + skipAnalyzers.length + ")");
        
        // Run analyzers one by one
        for (Analyzer a : toRun) {
            try {
                a.added(currentProgram, null, monitor);
            } catch (Exception e) {
                print("Analyzer " + a.getName() + " failed: " + e.getMessage());
            }
        }
        
        // Decompile all functions
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        
        FunctionManager fm = currentProgram.getFunctionManager();
        FunctionIterator iter = fm.getFunctions(true);
        int count = 0;
        while (iter.hasNext()) {
            Function f = iter.next();
            DecompileResults res = decomp.decompileFunction(f, 30, monitor);
            if (res != null && res.decompileCompleted()) {
                pw.println("===== " + f.getName() + " @ " + f.getEntryPoint() + " =====");
                pw.println(res.getDecompiledFunction().getC());
                pw.println();
                count++;
            }
        }
        decomp.dispose();
        pw.close();
        print("Exported " + count + " functions to " + outFile);
    }
}
