import logging
import time
from dataclasses import dataclass
from typing import Any, List, Optional

import requests

API_URL = "https://jsonplaceholder.typicode.com/todos"
TIMEOUT_SECONDS = 10
MAX_ATTEMPTS = 3
RETRY_INTERVAL_SECONDS = 2

FINALIZADA = "FINALIZADA"
PENDENTE = "PENDENTE"
REJEITADA = "REJEITADA"

logger = logging.getLogger(__name__)


@dataclass
class Relatorio:
    consultados: int = 0
    processados: int = 0
    atualizados: int = 0
    ignorados: int = 0
    erros: int = 0
    tempo_execucao: float = 0.0


def configurar_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler("automacao.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def validar_tarefa(tarefa: Any) -> bool:
    if not isinstance(tarefa, dict):
        return False

    id_tarefa = tarefa.get("id")
    if (
        isinstance(id_tarefa, bool)
        or not isinstance(id_tarefa, int)
        or id_tarefa <= 0
    ):
        return False

    titulo = tarefa.get("title")
    if not isinstance(titulo, str) or not titulo.strip():
        return False

    return isinstance(tarefa.get("completed"), bool)


def classificar_tarefa(tarefa: Any) -> str:
    if not isinstance(tarefa, dict) or not validar_tarefa(tarefa):
        return REJEITADA

    if tarefa["completed"]:
        return FINALIZADA
    return PENDENTE


def requisitar_com_tentativas(
    session: requests.Session, metodo: str, url: str, **kwargs: Any
) -> requests.Response:
    for tentativa in range(1, MAX_ATTEMPTS + 1):
        try:
            resposta = session.request(
                metodo,
                url,
                timeout=TIMEOUT_SECONDS,
                **kwargs,
            )
            resposta.raise_for_status()
            return resposta
        except requests.RequestException as erro:
            resposta_erro = getattr(erro, "response", None)
            status_code = (
                resposta_erro.status_code if resposta_erro is not None else None
            )
            erro_permanente = (
                status_code is not None
                and 400 <= status_code < 500
                and status_code not in (408, 429)
            )

            if erro_permanente or tentativa == MAX_ATTEMPTS:
                raise

            logger.warning(
                "Falha na requisição %s %s (tentativa %s/%s): %s",
                metodo,
                url,
                tentativa,
                MAX_ATTEMPTS,
                erro,
            )
            time.sleep(RETRY_INTERVAL_SECONDS)

    raise RuntimeError("A requisição terminou sem resposta.")


def buscar_tarefas(session: requests.Session) -> List[Any]:
    resposta = requisitar_com_tentativas(session, "GET", API_URL)
    tarefas = resposta.json()
    if not isinstance(tarefas, list):
        raise ValueError("A resposta da API deveria ser uma lista de tarefas.")
    return tarefas


def atualizar_tarefa(session: requests.Session, id_tarefa: int) -> None:
    requisitar_com_tentativas(
        session,
        "PATCH",
        "{}/{}".format(API_URL, id_tarefa),
        json={"completed": True},
    )


def processar_tarefas(
    tarefas: List[Any],
    session: requests.Session,
    relatorio: Relatorio,
) -> None:
    for tarefa in tarefas:
        relatorio.processados += 1
        status = classificar_tarefa(tarefa)

        if status == REJEITADA:
            relatorio.ignorados += 1
            logger.warning("Tarefa rejeitada pela validação: %r", tarefa)
            continue

        id_tarefa = tarefa["id"]
        if status == FINALIZADA:
            relatorio.ignorados += 1
            logger.info("Tarefa %s já está finalizada; PATCH não necessário.", id_tarefa)
            continue

        try:
            atualizar_tarefa(session, id_tarefa)
        except requests.RequestException:
            relatorio.erros += 1
            logger.exception("Falha ao atualizar a tarefa %s.", id_tarefa)
            continue

        relatorio.atualizados += 1
        logger.info(
            "Tarefa %s classificada como %s e atualizada para completed=true.",
            id_tarefa,
            PENDENTE,
        )


def imprimir_relatorio(relatorio: Relatorio) -> None:
    resumo = (
        "\nRelatório da automação\n"
        "Consultados: {}\n"
        "Processados: {}\n"
        "Atualizados: {}\n"
        "Ignorados: {}\n"
        "Erros: {}\n"
        "Tempo de execução: {:.2f} segundos"
    ).format(
        relatorio.consultados,
        relatorio.processados,
        relatorio.atualizados,
        relatorio.ignorados,
        relatorio.erros,
        relatorio.tempo_execucao,
    )
    print(resumo)
    logger.info(resumo.replace("\n", " | "))


def executar_automacao(
    session: Optional[requests.Session] = None,
) -> Relatorio:
    inicio = time.perf_counter()
    relatorio = Relatorio()
    cliente = session if session is not None else requests.Session()

    try:
        try:
            tarefas = buscar_tarefas(cliente)
        except (requests.RequestException, ValueError):
            relatorio.erros += 1
            logger.exception("Não foi possível consultar ou interpretar as tarefas.")
        else:
            relatorio.consultados = len(tarefas)
            logger.info("Consulta concluída: %s tarefa(s) recebida(s).", len(tarefas))
            processar_tarefas(tarefas, cliente, relatorio)
    finally:
        relatorio.tempo_execucao = time.perf_counter() - inicio
        if session is None:
            cliente.close()

    imprimir_relatorio(relatorio)
    return relatorio


def main() -> int:
    configurar_logging()
    relatorio = executar_automacao()
    return 1 if relatorio.erros else 0


if __name__ == "__main__":
    raise SystemExit(main())
