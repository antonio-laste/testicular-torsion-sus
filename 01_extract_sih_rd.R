# =====================================================================
# Torção testicular no SUS, 2008–2025: extração dos microdados SIH-RD
#
# O que faz: baixa os arquivos RD do SIH/SUS (um por UF e mês), guarda só
# as internações de torção testicular e salva um CSV pequeno para análise.
# Pode ser interrompido e retomado: o que já foi baixado não é baixado de novo.
#
# Como rodar (R >= 4.1 e RStudio):
#   1. Abra este arquivo no RStudio.
#   2. Rode primeiro com MODO_TESTE <- TRUE (1 UF, 1 mês, ~1 min).
#   3. Se der certo, mude para FALSE e rode tudo (Ctrl+Shift+Enter).
#      Leva algumas horas (5.832 arquivos); deixe rodando à noite.
#   4. Envie para o Claude o arquivo final: torcao_sih_2008_2025.csv
# =====================================================================

MODO_TESTE <- TRUE   # <- mude para FALSE depois do teste

# ---- Pacotes --------------------------------------------------------
if (!requireNamespace("remotes", quietly = TRUE)) install.packages("remotes")
if (!requireNamespace("microdatasus", quietly = TRUE) ||
    utils::packageVersion("microdatasus") < "3.0.0") {
  remotes::install_github("rfsaldanha/microdatasus")
}
if (!requireNamespace("data.table", quietly = TRUE)) install.packages("data.table")
library(microdatasus)
library(data.table)

# ---- Parâmetros -----------------------------------------------------
PASTA <- file.path(path.expand("~"), "torcao_sih")   # pasta de trabalho
dir.create(file.path(PASTA, "partes"), recursive = TRUE, showWarnings = FALSE)

UFS <- c("AC","AL","AM","AP","BA","CE","DF","ES","GO","MA","MG","MS","MT",
         "PA","PB","PE","PI","PR","RJ","RN","RO","RR","RS","SC","SE","SP","TO")
ANOS  <- 2008:2026   # 2026 captura AIH de 2025 faturadas com atraso; meses ainda não publicados aparecem como "falhou" (normal)
MESES <- 1:12

if (MODO_TESTE) { UFS <- "RS"; ANOS <- 2019; MESES <- 7 }

# Procedimentos SIGTAP de interesse
PROCS <- c(
  "0409040223",  # Tratamento cirúrgico de torção do testículo/cordão (salvamento)
  "0409040169",  # Orquiectomia unilateral (perda, se CID N44)
  "0409040096",  # Exploração cirúrgica da bolsa escrotal (sensibilidade)
  "0409040126",  # Orquidopexia bilateral (registro, se CID N44)
  "0409040134"   # Orquidopexia unilateral (registro, se CID N44)
)

# Colunas guardadas (as que não existirem em anos antigos ficam como NA)
VARS <- c("ANO_CMPT","MES_CMPT","UF_ZI","N_AIH","IDENT","CNES","MUNIC_MOV",
          "MUNIC_RES","NASC","SEXO","IDADE","COD_IDADE","RACA_COR",
          "DT_INTER","DT_SAIDA","DIAS_PERM","CAR_INT","PROC_SOLIC","PROC_REA",
          "DIAG_PRINC","DIAG_SECUN","VAL_TOT","MORTE","COBRANCA","GESTAO",
          "NATUREZA","NAT_JUR","COMPLEX")

# ---- Loop por ano, mês e UF ----------------------------------------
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
  if (is.null(dados)) { falhas[[length(falhas) + 1]] <- c(uf, ano, mes); cat("falhou\n"); next }
  dados <- as.data.table(dados)
  for (v in setdiff(VARS, names(dados))) dados[, (v) := NA_character_]
  dados <- dados[, ..VARS]
  dados[, `:=`(PROC_REA = trimws(as.character(PROC_REA)),
               DIAG_PRINC = toupper(trimws(as.character(DIAG_PRINC))))]
  sel <- dados[startsWith(DIAG_PRINC, "N44") |
               PROC_REA == "0409040223"]
  sel[, ARQ_UF := uf]
  fwrite(sel, arq)          # salva mesmo vazio, para marcar como feito
  cat(nrow(dados), "AIH lidas,", nrow(sel), "selecionadas\n")
  rm(dados, sel); gc(verbose = FALSE)
}

# ---- Juntar tudo ----------------------------------------------------
partes <- list.files(file.path(PASTA, "partes"), full.names = TRUE)
ler <- function(f) {
  if (file.size(f) == 0) return(NULL)           # mês sem nenhuma torção: arquivo vazio
  tryCatch(fread(f, colClasses = "character"), error = function(e) NULL)
}
base <- rbindlist(lapply(partes, ler), fill = TRUE)
saida <- file.path(PASTA, if (MODO_TESTE) "TESTE_torcao.csv" else "torcao_sih_2008_2025.csv")
fwrite(base, saida)

cat("\n==== RESUMO ====\n")
cat("Arquivos processados:", length(partes), " | Falhas nesta rodada:", length(falhas), "\n")
if (length(falhas)) print(do.call(rbind, falhas))
cat("Registros salvos:", nrow(base), "\n")
print(base[, .N, by = .(PROC_REA, N44 = startsWith(DIAG_PRINC, "N44"))][order(-N)])
cat("\nArquivo final:", saida, "\n")
cat("Se houve falhas, rode o script de novo: ele só tenta o que faltou.\n")
