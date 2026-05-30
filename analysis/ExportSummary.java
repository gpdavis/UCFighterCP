// Export a concise reverse-engineering summary to the headless console.
// @category UCFighter

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Iterator;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.data.DataType;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;
import ghidra.program.model.symbol.SymbolType;

public class ExportSummary extends GhidraScript {

    @Override
    protected void run() throws Exception {
        println("=== RE_SUMMARY_START ===");
        println("Program: " + currentProgram.getName());
        println("Language: " + currentProgram.getLanguage());

        ArrayList<String> externalFuncs = new ArrayList<>();
        SymbolIterator it = currentProgram.getSymbolTable().getAllSymbols(true);
        while (it.hasNext()) {
            Symbol s = it.next();
            if (s.getSymbolType() == SymbolType.FUNCTION && s.isExternal()) {
                externalFuncs.add(s.getName(true));
            }
        }
        Collections.sort(externalFuncs);
        println("ExternalFunctionCount: " + externalFuncs.size());
        println("--- External Functions (first 180) ---");
        for (int i = 0; i < externalFuncs.size() && i < 180; i++) {
            println(externalFuncs.get(i));
        }

        FunctionManager fm = currentProgram.getFunctionManager();
        ArrayList<Function> funcs = new ArrayList<>();
        Iterator<Function> fit = fm.getFunctions(true).iterator();
        while (fit.hasNext()) {
            funcs.add(fit.next());
        }
        Collections.sort(funcs, Comparator.comparing(f -> f.getEntryPoint()));
        println("FunctionCount: " + funcs.size());
        println("--- Functions (first 220) ---");
        for (int i = 0; i < funcs.size() && i < 220; i++) {
            Function f = funcs.get(i);
            println(f.getEntryPoint() + " " + f.getName());
        }

        println("--- Candidate Strings ---");
        Listing listing = currentProgram.getListing();
        Iterator<Data> dataIt = listing.getDefinedData(true).iterator();
        int found = 0;
        while (dataIt.hasNext() && found < 220) {
            Data d = dataIt.next();
            DataType dt = d.getDataType();
            if (dt == null) {
                continue;
            }
            String dtName = dt.getName().toLowerCase();
            if (!(dtName.contains("string") || dtName.contains("char"))) {
                continue;
            }
            Object v = d.getValue();
            if (v == null) {
                continue;
            }
            String s = v.toString();
            String lower = s.toLowerCase();
            if (lower.contains("data\\") || lower.contains("player") || lower.contains("level") ||
                lower.contains("round") || lower.contains("fight") || lower.contains(".bmp") || lower.contains(".wav") ||
                lower.contains("direct3d") || lower.contains("directinput") || lower.contains("directsound")) {
                println(d.getAddress() + " " + s);
                found++;
            }
        }

        println("=== RE_SUMMARY_END ===");
    }
}
