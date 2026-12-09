// Bateria 10 - script do Ghidra (roda ANTES da analise): desliga os analisadores lentos que a bateria nao usa.
// So precisamos da lista de strings (analisador "ASCII Strings"); a analise completa levava ~14 minutos (Stack 290 s,
// Constant Reference 260 s, Disassemble Entry Points 124 s) e parecia travada. Nada e gravado no programa do cofre.
// @category Arca
import ghidra.app.script.GhidraScript;

public class PreAnalise extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] lentos = {
            "Stack", "x86 Constant Reference Analyzer", "Disassemble Entry Points", "Function ID",
            "Scalar Operand References", "Non-Returning Functions - Discovered", "Decompiler Switch Analysis",
            "Decompiler Switch Analysis - One Time", "Shared Return Calls", "Create Address Tables",
            "Subroutine References", "Reference", "Data Reference", "Windows x86 PE Exception Handling",
            "Windows x86 PE RTTI Analyzer", "Condense Filler Bytes", "Embedded Media", "Call-Fixup Installer",
            "Call Convention ID", "Function Start Search", "Function Start Search After Code",
            "Function Start Search After Data", "Non-Returning Functions - Known", "Variadic Function Signature Override",
            "Apply Data Archives", "DWARF", "Demangler Microsoft", "Demangler GNU", "GCC Exception Handlers",
            "Decompiler Parameter ID", "Aggressive Instruction Finder", "Stack Depth Analysis"
        };
        for (String nome : lentos) {
            try {
                setAnalysisOption(currentProgram, nome, "false");
            } catch (Exception e) {
                println("PreAnalise: opcao ignorada (" + nome + "): " + e.getMessage());
            }
        }
        println("PreAnalise: analisadores lentos desligados; ficam os leves, incluindo ASCII Strings.");
    }
}
