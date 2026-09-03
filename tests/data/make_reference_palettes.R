# Records every COL1 and COL2 palette at n = 200 and n = 7 from R corrplot
# 0.95. Output: tests/data/r_palettes.json. Run from the repository root:
#     Rscript tests/data/make_reference_palettes.R
library(corrplot)
library(jsonlite)
stopifnot(packageVersion("corrplot") == "0.95")
seq_names <- c("Oranges", "Purples", "Reds", "Blues", "Greens", "Greys",
               "OrRd", "YlOrRd", "YlOrBr", "YlGn")
div_names <- c("RdBu", "BrBG", "PiYG", "PRGn", "PuOr", "RdYlBu")
out <- list(COL1 = list(), COL2 = list())
for (n in c(7, 200)) {
  for (nm in seq_names) out$COL1[[paste(nm, n, sep = "_")]] <- COL1(nm, n)
  for (nm in div_names) out$COL2[[paste(nm, n, sep = "_")]] <- COL2(nm, n)
}
out$corrplot <- as.character(packageVersion("corrplot"))
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE),
           "tests/data/r_palettes.json")
