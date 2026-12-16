# =====================================================================
# Torção testicular: componentes das AIH de "cirurgias múltiplas" (SIH-SP)
# As AIH 0415010012 / 0415020034 não dizem no arquivo RD quais cirurgias
# foram feitas. O arquivo SP (serviços profissionais) lista cada ato.
# Este script baixa o SP por UF e mês e guarda só os atos das AIH de torção.
# Retomável como o anterior. Rode com MODO_TESTE <- TRUE primeiro.
# Entrada: ~/torcao_sih/torcao_sih_2008_2025.csv (gerado pelo script 01)
# Saída:   ~/torcao_sih/torcao_sp_atos.csv  (mande para o Claude)
# =====================================================================
MODO_TESTE <- TRUE   # <- mude para FALSE depois do teste

library(microdatasus); library(data.table)
PASTA <- file.path(path.expand("~"), "torcao_sih")
dir.create(file.path(PASTA, "partes_sp"), showWarnings = FALSE)

rd <- fread(file.path(PASTA, "torcao_sih_2008_2025.csv"), colClasses = "character")
rd <- rd[startsWith(DIAG_PRINC, "N44")]
alvo <- unique(rd$N_AIH)
# só os meses/UF em que há AIH de torção
meses <- unique(rd[, .(ARQ_UF, ano = as.integer(ANO_CMPT), mes = as.integer(MES_CMPT))])
setorder(meses, ano, mes, ARQ_UF)
if (MODO_TESTE) meses <- meses[ARQ_UF == "RS" & ano == 2019 & mes == 7]
cat("AIH-alvo:", length(alvo), "| arquivos SP a baixar:", nrow(meses), "\n")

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
  if (is.null(sp)) { cat("falhou\n"); next }
  sp <- as.data.table(sp)
  sp <- sp[as.character(SP_NAIH) %in% alvo]
  for (v in setdiff(KEEP, names(sp))) sp[, (v) := NA_character_]
  sp <- sp[, ..KEEP]                       # descarta CPF/CNS de profissionais
  fwrite(sp, arq)
  if (nrow(sp) == 0) cat("x", file = arq) # marca como feito mesmo sem atos
  cat(nrow(sp), "atos guardados\n")
  rm(sp); gc(verbose = FALSE)
}

partes <- list.files(file.path(PASTA, "partes_sp"), full.names = TRUE)
ler <- function(f) tryCatch({ x <- fread(f, colClasses = "character"); if ("SP_NAIH" %in% names(x)) x else NULL },
                            error = function(e) NULL)
base <- rbindlist(lapply(partes, ler), fill = TRUE)
saida <- file.path(PASTA, if (MODO_TESTE) "TESTE_sp.csv" else "torcao_sp_atos.csv")
fwrite(base, saida)
cat("\nArquivos:", length(partes), "| atos:", nrow(base), "| AIH cobertas:", uniqueN(base$SP_NAIH), "\n")
print(head(base[, .N, by = SP_ATOPROF][order(-N)], 15))
cat("Arquivo final:", saida, "\n")
