import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.address.*;
import ghidra.app.plugin.analyzer.*;
import ghidra.app.util.importer.*;
import ghidra.app.util.importer.elf.*;
import java.io.*;
import java.util.*;

public class ExportAllDecompiledNoFonts extends GhidraScript {
    public void run() throws Exception {
        String[] args = getScriptArgs();
        String outFile = (args.length > 0) ? args[0] : "/tmp/decompiled.txt";
        PrintWriter pw = new PrintWriter(new FileWriter(outFile));
        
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
