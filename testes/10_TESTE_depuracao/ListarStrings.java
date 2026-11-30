// Bateria 10 - script do Ghidra (somente leitura): grava num arquivo as strings achadas no programa.
// @category Arca
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.DataIterator;
import java.io.PrintWriter;

public class ListarStrings extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) {
            printerr("faltou o caminho do arquivo de saida");
            return;
        }
        try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
            DataIterator it = currentProgram.getListing().getDefinedData(true);
            while (it.hasNext() && !monitor.isCancelled()) {
                Data d = it.next();
                if (d.hasStringValue() && d.getValue() != null) {
                    String s = d.getValue().toString().replace("\r", " ").replace("\n", " ");
                    if (s.length() >= 6) {
                        out.println("STR|" + s);
                    }
                }
            }
        }
    }
}
