#@category UCFighter
# Headless Ghidra script: export imports, function list, and snippets.

from ghidra.app.script import GhidraScript
from ghidra.app.decompiler import DecompInterface
from ghidra.program.model.symbol import SymbolType
from ghidra.program.model.address import AddressSet
from java.io import FileWriter, BufferedWriter, File


def addr_to_str(addr):
    if addr is None:
        return ""
    return str(addr)


def write_line(w, text):
    w.write(text)
    w.newLine()


args = getScriptArgs()
out_path = "analysis/ghidra_summary.txt"
if len(args) >= 1 and args[0]:
    out_path = args[0]

if out_path.startswith("/") or (len(out_path) > 2 and out_path[1] == ':'):
    full_out = out_path
else:
    full_out = str(File(out_path).getAbsolutePath())

fw = FileWriter(full_out)
bw = BufferedWriter(fw)

try:
    write_line(bw, "=== Program ===")
    write_line(bw, "Name: " + currentProgram.getName())
    write_line(bw, "Language: " + str(currentProgram.getLanguage()))
    write_line(bw, "CompilerSpec: " + str(currentProgram.getCompilerSpec()))
    write_line(bw, "")

    write_line(bw, "=== External Symbols / Imports (first 300) ===")
    symtab = currentProgram.getSymbolTable()
    externals = []
    it = symtab.getAllSymbols(True)
    while it.hasNext():
        s = it.next()
        if s.getSymbolType() == SymbolType.FUNCTION and s.isExternal():
            externals.append(s)

    externals = sorted(externals, key=lambda s: s.getName())
    max_ext = min(len(externals), 300)
    for i in range(max_ext):
        s = externals[i]
        write_line(bw, "%s @ %s" % (s.getName(True), addr_to_str(s.getAddress())))
    write_line(bw, "Total external funcs: %d" % len(externals))
    write_line(bw, "")

    write_line(bw, "=== Functions (first 500 by address) ===")
    fm = currentProgram.getFunctionManager()
    funcs = []
    fit = fm.getFunctions(True)
    while fit.hasNext():
        funcs.append(fit.next())

    funcs = sorted(funcs, key=lambda f: f.getEntryPoint())
    max_fn = min(len(funcs), 500)
    for i in range(max_fn):
        f = funcs[i]
        write_line(bw, "%s @ %s" % (f.getName(), addr_to_str(f.getEntryPoint())))
    write_line(bw, "Total funcs: %d" % len(funcs))
    write_line(bw, "")

    write_line(bw, "=== Candidate strings (containing data/level/player/round/fight) ===")
    listing = currentProgram.getListing()
    defined = listing.getDefinedData(True)
    count = 0
    while defined.hasNext() and count < 300:
        d = defined.next()
        dtname = str(d.getDataType())
        if "string" not in dtname.lower() and "unicode" not in dtname.lower() and "TerminatedCString" not in dtname:
            continue
        val = d.getValue()
        if val is None:
            continue
        s = str(val)
        ls = s.lower()
        if ("data\\" in ls or "level" in ls or "player" in ls or "round" in ls or "fight" in ls or ".bmp" in ls or ".wav" in ls):
            write_line(bw, "%s: %s" % (addr_to_str(d.getAddress()), s))
            count += 1
    write_line(bw, "")

    write_line(bw, "=== Decompiled snippets for likely game-loop funcs ===")
    di = DecompInterface()
    di.openProgram(currentProgram)

    candidates = []
    for f in funcs:
        n = f.getName().lower()
        if ("main" in n or "update" in n or "render" in n or "draw" in n or "input" in n or "init" in n or "state" in n or "menu" in n or "fight" in n or "round" in n):
            candidates.append(f)
    candidates = candidates[:25]

    for f in candidates:
        write_line(bw, "--- %s @ %s ---" % (f.getName(), addr_to_str(f.getEntryPoint())))
        res = di.decompileFunction(f, 30, monitor)
        if res is None or not res.decompileCompleted():
            write_line(bw, "[decompile failed]")
            write_line(bw, "")
            continue
        c = res.getDecompiledFunction().getC()
        lines = c.splitlines()
        limit = min(len(lines), 80)
        for i in range(limit):
            write_line(bw, lines[i])
        if len(lines) > limit:
            write_line(bw, "... [truncated] ...")
        write_line(bw, "")

finally:
    bw.close()

print("Wrote summary to: " + full_out)
