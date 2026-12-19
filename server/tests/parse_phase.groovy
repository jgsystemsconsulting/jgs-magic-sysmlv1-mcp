// Parse-only oracle: compile to CONVERSION (grammar and AST, no class resolution), never execute.
import org.codehaus.groovy.control.CompilationUnit
import org.codehaus.groovy.control.Phases
def dir = new File(args[0])
int ok = 0, bad = 0
dir.listFiles().findAll { it.name.endsWith('.groovy') }.sort().each { f ->
    try {
        def cu = new CompilationUnit()
        cu.addSource(f.name, f.getText('UTF-8'))
        cu.compile(Phases.CONVERSION)
        ok++
    } catch (Throwable t) {
        bad++
        println "PARSE_FAIL ${f.name}: ${t.getClass().getSimpleName()}"
    }
}
println "parsed_ok=${ok} parse_fail=${bad}"
