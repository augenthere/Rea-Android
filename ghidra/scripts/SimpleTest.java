import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;

public class SimpleTest extends GhidraScript {
    public void run() throws Exception {
        FunctionManager fm = currentProgram.getFunctionManager();
        println("Function count: " + fm.getFunctionCount());
        for (Function f : fm.getFunctions(true)) {
            println("FUNC: " + f.getName() + " @ " + f.getEntryPoint());
        }
    }
}
