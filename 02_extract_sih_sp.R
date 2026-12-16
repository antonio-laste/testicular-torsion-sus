# =====================================================================
# Testicular torsion: components of "multiple surgery" AIHs (SIH-SP)
# AIHs billed as 04.15.01.001-2 / 04.15.02.003-4 do not show in the RD file
# which operations were performed; the SP (professional services) file lists
# every act. This script downloads SP files by state and month and keeps only
# the acts of the torsion AIHs. Resumable. Run with TEST_MODE <- TRUE first.
# Input:  ~/torcao_sih/torcao_sih_2008_2025.csv (script 01)
# Output: ~/torcao_sih/torcao_sp_atos.csv
# =====================================================================
TEST_MODE <- TRUE   # <- set to FALSE after the test run

library(microdatasus); library(data.table)
PASTA <- file.path(path.expand("~"), "torcao_sih")
dir.create(file.path(PASTA, "partes_sp"), showWarnings = FALSE)

rd <- fread(file.path(PASTA, "torcao_sih_2008_2025.csv"), colClasses = "character")
rd <- rd[startsWith(DIAG_PRINC, "N44")]
alvo <- unique(rd$N_AIH)
# only state-months that contain torsion AIHs
meses <- unique(rd[, .(ARQ_UF, ano = as.integer(ANO_CMPT), mes = as.integer(MES_CMPT))])
setorder(meses, ano, mes, ARQ_UF)
if (TEST_MODE) meses <- meses[ARQ_UF == "RS" & ano == 2019 & mes == 7]
cat("Target AIHs:", length(alvo), "| SP files to download:", nrow(meses), "\n")

KEEP <- c("SP_NAIH","SP_PROCREA","SP_ATOPROF","SP_QTD_ATO","SP_QT_PROC","SP_CIDPRI",
          "SP_CIDSEC","SP_DTINTER","SP_CNES","SP_AA","SP_MM","SP_VALATO","SP_PF_CBO","SP_TP_ATO")

for (i in seq_len(nrow(meses))) {
  uf <- meses$ARQ_UF[i]; ano <- meses$ano[i]; mes <- meses$mes[i]
  arq <- file.path(PASTA, "partes_sp", sprintf("%s_%d_%02d.csv", uf, ano, mes))
  if (file.exists(arq)) next
  cat(sprintf("[%s] %d/%d %s %d-%02d ... ", format(Sys.time(), "%H:%M"), i, nrow(meses), uf, ano, mes))
  sp <- tryCatch(fetch_datasus(year_start = ano, month_start = mes, year_end = ano, month_end = mes,
                               uf = uf, information_system = "SIH-SP", quiet = TRUE, timeout = 900),
                 error = function(e) { message("ERRO: ", conditionMessage(e)); NULL })
  if (is.null(sp)) { cat("failed\n"); next }
  sp <- as.data.table(sp)
  sp <- sp[as.character(SP_NAIH) %in% alvo]
  for (v in setdiff(KEEP, names(sp))) sp[, (v) := NA_character_]
  sp <- sp[, ..KEEP]                       # drops professionals' personal identifiers (CPF/CNS)
  fwrite(sp, arq)
  if (nrow(sp) == 0) cat("x", file = arq) # marks as done even without acts
  cat(nrow(sp), "acts kept\n")
  rm(sp); gc(verbose = FALSE)
}

partes <- list.files(file.path(PASTA, "partes_sp"), full.names = TRUE)
ler <- function(f) tryCatch({ x <- fread(f, colClasses = "character"); if ("SP_NAIH" %in% names(x)) x else NULL },
                            error = function(e) NULL)
base <- rbindlist(lapply(partes, ler), fill = TRUE)
saida <- file.path(PASTA, if (TEST_MODE) "TEST_sp.csv" else "torcao_sp_atos.csv")
fwrite(base, saida)
cat("\nFiles:", length(partes), "| acts:", nrow(base), "| AIHs covered:", uniqueN(base$SP_NAIH), "\n")
print(head(base[, .N, by = SP_ATOPROF][order(-N)], 15))
cat("Output file:", saida, "\n")
