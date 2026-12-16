# =====================================================================
# Testicular torsion in the SUS, 2008-2025: extraction of SIH-RD microdata
#
# Downloads the SIH/SUS RD files (one per state and processing month),
# keeps only testicular torsion admissions and saves a small CSV.
# Resumable: files already processed are skipped on re-run.
#
# How to run (R >= 4.1):
#   1. Run once with TEST_MODE <- TRUE (1 state, 1 month, ~1 min).
#   2. Set TEST_MODE <- FALSE and run the whole script.
#      It takes several hours (5,832 files).
#   3. Output: ~/torcao_sih/torcao_sih_2008_2025.csv
# =====================================================================

TEST_MODE <- TRUE   # <- set to FALSE after the test run

# ---- Packages -------------------------------------------------------
if (!requireNamespace("remotes", quietly = TRUE)) install.packages("remotes")
if (!requireNamespace("microdatasus", quietly = TRUE) ||
    utils::packageVersion("microdatasus") < "3.0.0") {
  remotes::install_github("rfsaldanha/microdatasus")
}
if (!requireNamespace("data.table", quietly = TRUE)) install.packages("data.table")
library(microdatasus)
library(data.table)

# ---- Parameters -----------------------------------------------------
PASTA <- file.path(path.expand("~"), "torcao_sih")   # working folder
dir.create(file.path(PASTA, "partes"), recursive = TRUE, showWarnings = FALSE)

UFS <- c("AC","AL","AM","AP","BA","CE","DF","ES","GO","MA","MG","MS","MT",
         "PA","PB","PE","PI","PR","RJ","RN","RO","RR","RS","SC","SE","SP","TO")
ANOS  <- 2008:2026   # 2026 captures 2025 admissions billed late; months not yet published are reported as "failed" (expected)
MESES <- 1:12

if (TEST_MODE) { UFS <- "RS"; ANOS <- 2019; MESES <- 7 }

# Selection: principal diagnosis N44, or procedure 04.09.04.022-3 (surgical
# treatment of testicular torsion). Outcome classification is done in Python
# (script 03) from the professional services acts (SIH-SP, script 02).

# Columns kept (columns absent in older years are filled with NA)
VARS <- c("ANO_CMPT","MES_CMPT","UF_ZI","N_AIH","IDENT","CNES","MUNIC_MOV",
          "MUNIC_RES","NASC","SEXO","IDADE","COD_IDADE","RACA_COR",
          "DT_INTER","DT_SAIDA","DIAS_PERM","CAR_INT","PROC_SOLIC","PROC_REA",
          "DIAG_PRINC","DIAG_SECUN","VAL_TOT","MORTE","COBRANCA","GESTAO",
          "NATUREZA","NAT_JUR","COMPLEX")

# ---- Loop over year, month and state ---------------------------------
falhas <- list()
for (ano in ANOS) for (mes in MESES) for (uf in UFS) {
  arq <- file.path(PASTA, "partes", sprintf("%s_%d_%02d.csv", uf, ano, mes))
  if (file.exists(arq)) next
  cat(sprintf("[%s] %s %d-%02d ... ", format(Sys.time(), "%H:%M"), uf, ano, mes))
  dados <- tryCatch(
    fetch_datasus(year_start = ano, month_start = mes,
                  year_end = ano, month_end = mes,
                  uf = uf, information_system = "SIH-RD",
                  quiet = TRUE, timeout = 600),
    error = function(e) { message("ERRO: ", conditionMessage(e)); NULL })
  if (is.null(dados)) { falhas[[length(falhas) + 1]] <- c(uf, ano, mes); cat("failed\n"); next }
  dados <- as.data.table(dados)
  for (v in setdiff(VARS, names(dados))) dados[, (v) := NA_character_]
  dados <- dados[, ..VARS]
  dados[, `:=`(PROC_REA = trimws(as.character(PROC_REA)),
               DIAG_PRINC = toupper(trimws(as.character(DIAG_PRINC))))]
  sel <- dados[startsWith(DIAG_PRINC, "N44") |
               PROC_REA == "0409040223"]
  sel[, ARQ_UF := uf]
  fwrite(sel, arq)          # saved even if empty, to mark as done
  cat(nrow(dados), "AIHs read,", nrow(sel), "selected\n")
  rm(dados, sel); gc(verbose = FALSE)
}

# ---- Combine ----------------------------------------------------------
partes <- list.files(file.path(PASTA, "partes"), full.names = TRUE)
ler <- function(f) {
  if (file.size(f) == 0) return(NULL)           # month without any torsion: empty file
  tryCatch(fread(f, colClasses = "character"), error = function(e) NULL)
}
base <- rbindlist(lapply(partes, ler), fill = TRUE)
saida <- file.path(PASTA, if (TEST_MODE) "TEST_torcao.csv" else "torcao_sih_2008_2025.csv")
fwrite(base, saida)

cat("\n==== SUMMARY ====\n")
cat("Files processed:", length(partes), " | Failures in this run:", length(falhas), "\n")
if (length(falhas)) print(do.call(rbind, falhas))
cat("Records saved:", nrow(base), "\n")
print(base[, .N, by = .(PROC_REA, N44 = startsWith(DIAG_PRINC, "N44"))][order(-N)])
cat("\nOutput file:", saida, "\n")
cat("If there were failures, run the script again: only missing files are retried.\n")
