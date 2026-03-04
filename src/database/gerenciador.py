"""
Gerenciador de Banco de Dados 
Versão: 1.0 
"""
import os
import psycopg2
from psycopg2.extras import RealDictCursor, execute_values
from dotenv import load_dotenv
from loguru import logger
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager
from datetime import datetime

load_dotenv()

class GerenciadorBancoDados:
    """
    Uso:
        db = GerenciadorBancoDados()
        autor_id = db.inserir_autor('usuario123', 1)
        comentario_id = db.inserir_comentario({...})
    """
   
    def __init__(self):
        self.parametros_conexao = {
            'host': os.getenv('DB_HOST'),
            'port': os.getenv('DB_PORT'),
            'database': os.getenv('DB_NAME'),
            'user': os.getenv('DB_USER'),
            'password': os.getenv('DB_PASSWORD')
        }
        self._testar_conexao()
   
    def _testar_conexao(self):
        try:
            with self.obter_conexao() as conn:
                with conn.cursor() as cursor:
                    cursor.execute('SELECT version()')
                    versao = cursor.fetchone()[0]
            logger.success(f"Conectado ao Banco: {versao[:30]}...")
        except Exception as e:
            logger.error(f"Falha ao conectar com o Banco: {e}")
            raise
   
    @contextmanager
    def obter_conexao(self):
        """      Uso:
            with db.obter_conexao() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT * FROM comentarios")
        """
        conn = psycopg2.connect(**self.parametros_conexao)
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Erro na transação: {e}")
            raise
        finally:
            conn.close()
   
    def executar_query(self, query: str, parametros: tuple = None,
                       buscar: bool = True) -> Optional[List[Dict]]:
        """ Args:
            query: SQL query
            parametros: Tupla com parâmetros para query parametrizada
            buscar: Se True, retorna resultados. Se False, apenas executa.
       
        Returns:
            Lista de dicionários com resultados (se buscar=True)
           
        Exemplo:
            resultados = db.executar_query(
                "SELECT * FROM autores WHERE plataforma_id = %s",
                (1,)
            )
        """
        with self.obter_conexao() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query, parametros)
               
                if buscar:
                    resultados = cursor.fetchall()
                    return [dict(linha) for linha in resultados]
                return None
   
   
    def obter_plataforma_id(self, nome: str) -> int:
        """
        Retorna ID da plataforma pelo nome
       
        Args:
            nome: Nome da plataforma ('Reddit', 'StackExchange', etc)
       
        Returns:
            plataforma_id
       
        Raises:
            ValueError: Se plataforma não existir
        """
        resultado = self.executar_query(
            "SELECT plataforma_id FROM plataformas WHERE nome = %s",
            (nome,)
        )
       
        if resultado:
            return resultado[0]['plataforma_id']
       
        raise ValueError(f"Plataforma '{nome}' não encontrada no banco")
   
    def inserir_autor(self, nome: str, plataforma_id: int,
                      experiencia: str = None, cargo: str = None,
                      experiencia_scrum: str = None) -> int:
        """
        Insere ou atualiza autor no banco
       
        Args:
            nome: Username do autor
            plataforma_id: ID da plataforma
            experiencia: Nível de experiência (iniciante, intermediario, avancado, expert)
            cargo: Cargo inferido (desenvolvedor, scrum_master, etc)
            experiencia_scrum: Experiência com Scrum (0-1ano, 1-3anos, etc)
       
        Returns:
            autor_id
       
        Exemplo:
            autor_id = db.inserir_autor(
                nome='joao_silva',
                plataforma_id=1,
                experiencia='intermediario',
                cargo='desenvolvedor',
                experiencia_scrum='1-3anos'
            )
        """
        query = """
            INSERT INTO autores (nome, plataforma_id, experiencia, cargo, experiencia_scrum)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (nome, plataforma_id) DO UPDATE SET
                experiencia = EXCLUDED.experiencia,
                cargo = EXCLUDED.cargo,
                experiencia_scrum = EXCLUDED.experiencia_scrum
            RETURNING autor_id
        """
       
        resultado = self.executar_query(
            query,
            (nome, plataforma_id, experiencia, cargo, experiencia_scrum)
        )
       
        return resultado[0]['autor_id']
   
    def inserir_comentario(self, dados_comentario: Dict) -> Optional[int]:
        """
        Insere comentário no banco (ignora duplicatas)
       
        Args:
            dados_comentario: Dicionário com os dados do comentário
                {
                    'plataforma_id': int,
                    'externo_id': str,
                    'fonte_url': str,
                    'autor_id': int,
                    'conteudo': str,
                    'idioma': str (opcional, padrão 'en'),
                    'data_publicacao': datetime,
                    'upvotes': int (opcional),
                    'sentimento': str (opcional),
                    'sentimento_nota': float (opcional)
                }
       
        Returns:
            comentario_id se inserido com sucesso
            None se comentário já existir (duplicata)
       
        Exemplo:
            comentario_id = db.inserir_comentario({
                'plataforma_id': 1,
                'externo_id': 'abc123',
                'fonte_url': 'https://reddit.com/...',
                'autor_id': 5,
                'conteudo': 'Daily standups são muito longos...',
                'data_publicacao': datetime.now(),
                'upvotes': 42
            })
        """
        query = """
            INSERT INTO comentarios (
                plataforma_id, externo_id, fonte_url, autor_id, conteudo,
                idioma, data_publicacao, upvotes, sentimento, sentimento_nota
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (plataforma_id, externo_id) DO NOTHING
            RETURNING comentario_id
        """
       
        # Valores padrão para campos opcionais
        dados_comentario.setdefault('idioma', 'en')
        dados_comentario.setdefault('upvotes', None)
        dados_comentario.setdefault('sentimento', None)
        dados_comentario.setdefault('sentimento_nota', None)
       
        resultado = self.executar_query(
            query,
            (
                dados_comentario['plataforma_id'],
                dados_comentario['externo_id'],
                dados_comentario['fonte_url'],
                dados_comentario['autor_id'],
                dados_comentario['conteudo'],
                dados_comentario['idioma'],
                dados_comentario['data_publicacao'],
                dados_comentario['upvotes'],
                dados_comentario['sentimento'],
                dados_comentario['sentimento_nota']
            )
        )
       
        if resultado:
            logger.debug(f" Comentário {dados_comentario['externo_id']} inserido")
            return resultado[0]['comentario_id']
        else:
            logger.debug(f"Comentário {dados_comentario['externo_id']} já existe")
            return None
   
    def vincular_cerimonia(self, comentario_id: int, nome_cerimonia: str,
                           confianca: float):
        """
        Vincula comentário a uma cerimônia
       
        Args:
            comentario_id: ID do comentário
            nome_cerimonia: Nome da cerimônia ('Daily Standup', 'Sprint Planning', etc)
            confianca: Score de confiança da IA (0.00 a 1.00)
       
        Exemplo:
            db.vincular_cerimonia(123, 'Daily Standup', 0.85)
        """
        query = """
            INSERT INTO comentarios_cerimonias (comentario_id, cerimonia_id, confianca)
            SELECT %s, cerimonia_id, %s
            FROM cerimonias
            WHERE nome = %s
            ON CONFLICT (comentario_id, cerimonia_id) DO UPDATE
            SET confianca = EXCLUDED.confianca
        """
       
        self.executar_query(
            query,
            (comentario_id, confianca, nome_cerimonia),
            buscar=False
        )
       
        logger.debug(f"Comentário {comentario_id} vinculado a '{nome_cerimonia}'")
   
    def vincular_categoria(self, comentario_id: int, nome_categoria: str,
                           confianca: float):
        """
        Vincula comentário a uma categoria (benefício ou problema)
       
        Args:
            comentario_id: ID do comentário
            nome_categoria: Nome da categoria ('duracao_excessiva', 'comunicacao', etc)
            confianca: Score de confiança da IA (0.00 a 1.00)
       
        Exemplo:
            db.vincular_categoria(123, 'duracao_excessiva', 0.92)
        """
        query = """
            INSERT INTO comentarios_categorias (comentario_id, categoria_id, confianca)
            SELECT %s, categoria_id, %s
            FROM categorias
            WHERE nome = %s
            ON CONFLICT (comentario_id, categoria_id) DO UPDATE
            SET confianca = EXCLUDED.confianca
        """
       
        self.executar_query(
            query,
            (comentario_id, confianca, nome_categoria),
            buscar=False
        )
       
        logger.debug(f"Comentário {comentario_id} vinculado a categoria '{nome_categoria}'")
   
    def vincular_palavras_chave(self, comentario_id: int, palavras: List[str]):
        """
        Vincula comentário a palavras-chave
       
        Args:
            comentario_id: ID do comentário
            palavras: Lista de palavras-chave
       
        Exemplo:
            db.vincular_palavras_chave(123, ['longo', 'improdutivo', 'chato'])
        """
        if not palavras:
            return
       
        with self.obter_conexao() as conn:
            with conn.cursor() as cursor:
                # Inserir palavras-chave (ignorar duplicatas)
                execute_values(
                    cursor,
                    "INSERT INTO palavras_chave (palavra) VALUES %s ON CONFLICT (palavra) DO NOTHING",
                    [(palavra,) for palavra in palavras]
                )
               
                # Vincular ao comentário
                execute_values(
                    cursor,
                    """
                    INSERT INTO comentarios_palavras_chave (comentario_id, palavra_chave_id)
                    SELECT %s, palavra_chave_id
                    FROM palavras_chave
                    WHERE palavra = ANY(%s)
                    ON CONFLICT DO NOTHING
                    """,
                    [(comentario_id, palavras)]
                )
       
        logger.debug(f"✅ {len(palavras)} palavras-chave vinculadas ao comentário {comentario_id}")
   
    def marcar_como_processado(self, comentario_id: int):
        """
        Marca comentário como processado pela IA
       
        Args:
            comentario_id: ID do comentário
        """
        self.executar_query(
            "UPDATE comentarios SET processado = TRUE WHERE comentario_id = %s",
            (comentario_id,),
            buscar=False
        )
       
        logger.debug(f"Comentário {comentario_id} marcado como processado")
   
    # ========================================================================
    # MÉTODOS DE CONSULTA
    # ========================================================================
   
    def obter_comentarios_nao_processados(self, limite: int = 100) -> List[Dict]:
        """
        Retorna comentários que ainda não foram processados pela IA
       
        Args:
            limite: Número máximo de comentários a retornar
       
        Returns:
            Lista de dicionários com dados dos comentários
       
        Exemplo:
            comentarios = db.obter_comentarios_nao_processados(50)
            for comentario in comentarios:
                print(comentario['conteudo'])
        """
        query = """
            SELECT
                c.comentario_id,
                c.conteudo,
                c.externo_id,
                c.fonte_url,
                p.nome as plataforma,
                a.nome as autor
            FROM comentarios c
            JOIN plataformas p ON c.plataforma_id = p.plataforma_id
            JOIN autores a ON c.autor_id = a.autor_id
            WHERE c.processado = FALSE
            ORDER BY c.data_publicacao DESC
            LIMIT %s
        """
       
        return self.executar_query(query, (limite,))
   
    def obter_estatisticas(self) -> Dict:
        """
        Retorna estatísticas gerais do banco de dados
       
        Returns:
            Dicionário com estatísticas:
            {
                'total_comentarios': int,
                'comentarios_processados': int,
                'total_autores': int,
                'por_plataforma': {'Reddit': 100, 'StackExchange': 50},
                'por_sentimento': {'positivo': 30, 'negativo': 50, 'neutro': 20}
            }
        """
        stats = {}
       
        # Total de comentários
        resultado = self.executar_query("SELECT COUNT(*) as total FROM comentarios")
        stats['total_comentarios'] = resultado[0]['total']
       
        # Comentários processados
        resultado = self.executar_query(
            "SELECT COUNT(*) as total FROM comentarios WHERE processado = TRUE"
        )
        stats['comentarios_processados'] = resultado[0]['total']
       
        # Total de autores
        resultado = self.executar_query("SELECT COUNT(*) as total FROM autores")
        stats['total_autores'] = resultado[0]['total']
       
        # Por plataforma
        resultado = self.executar_query("""
            SELECT p.nome, COUNT(c.comentario_id) as total
            FROM plataformas p
            LEFT JOIN comentarios c ON p.plataforma_id = c.plataforma_id
            GROUP BY p.nome
        """)
        stats['por_plataforma'] = {r['nome']: r['total'] for r in resultado}
       
        # Por sentimento
        resultado = self.executar_query("""
            SELECT sentimento, COUNT(*) as total
            FROM comentarios
            WHERE processado = TRUE AND sentimento IS NOT NULL
            GROUP BY sentimento
        """)
        stats['por_sentimento'] = {r['sentimento']: r['total'] for r in resultado if r['sentimento']}
       
        return stats
   
    def obter_resumo_cerimonias(self) -> List[Dict]:
        """
        Retorna resumo de análises por cerimônia (usando view)
       
        Returns:
            Lista de dicionários com resumo por cerimônia
       
        Exemplo:
            resumo = db.obter_resumo_cerimonias()
            for cerimonia in resumo:
                print(f"{cerimonia['cerimonia']}: {cerimonia['sentimento_medio']}")
        """
        return self.executar_query("SELECT * FROM vw_resumo_cerimonias")
   
    def obter_principais_problemas(self, cerimonia: str = None) -> List[Dict]:
        """
        Retorna principais problemas identificados (usando view)
       
        Args:
            cerimonia: Nome da cerimônia para filtrar (opcional)
       
        Returns:
            Lista de dicionários com problemas e frequências
       
        Exemplo:
            problemas = db.obter_principais_problemas('Daily Standup')
            for problema in problemas:
                print(f"{problema['problema']}: {problema['frequencia']} menções")
        """
        if cerimonia:
            query = "SELECT * FROM vw_principais_problemas WHERE cerimonia = %s LIMIT 20"
            return self.executar_query(query, (cerimonia,))
        else:
            query = "SELECT * FROM vw_principais_problemas LIMIT 20"
            return self.executar_query(query)
   
    def buscar_comentarios(self, filtros: Dict = None, limite: int = 100) -> List[Dict]:
        """
        Busca comentários com filtros opcionais
       
        Args:
            filtros: Dicionário com filtros opcionais:
                {
                    'plataforma': str,
                    'cerimonia': str,
                    'sentimento': str,
                    'data_inicio': datetime,
                    'data_fim': datetime
                }
            limite: Número máximo de resultados
       
        Returns:
            Lista de comentários que atendem aos filtros
       
        Exemplo:
            comentarios = db.buscar_comentarios({
                'plataforma': 'Reddit',
                'sentimento': 'negativo'
            }, limite=50)
        """
        query = """
            SELECT
                c.comentario_id,
                c.conteudo,
                c.data_publicacao,
                c.sentimento,
                c.sentimento_nota,
                p.nome as plataforma,
                a.nome as autor
            FROM comentarios c
            JOIN plataformas p ON c.plataforma_id = p.plataforma_id
            JOIN autores a ON c.autor_id = a.autor_id
            WHERE c.processado = TRUE
        """
       
        parametros = []
       
        if filtros:
            if 'plataforma' in filtros:
                query += " AND p.nome = %s"
                parametros.append(filtros['plataforma'])
           
            if 'sentimento' in filtros:
                query += " AND c.sentimento = %s"
                parametros.append(filtros['sentimento'])
           
            if 'data_inicio' in filtros:
                query += " AND c.data_publicacao >= %s"
                parametros.append(filtros['data_inicio'])
           
            if 'data_fim' in filtros:
                query += " AND c.data_publicacao <= %s"
                parametros.append(filtros['data_fim'])
           
            if 'cerimonia' in filtros:
                query += """
                    AND c.comentario_id IN (
                        SELECT cc.comentario_id
                        FROM comentarios_cerimonias cc
                        JOIN cerimonias cer ON cc.cerimonia_id = cer.cerimonia_id
                        WHERE cer.nome = %s
                    )
                """
                parametros.append(filtros['cerimonia'])
       
        query += " ORDER BY c.data_publicacao DESC LIMIT %s"
        parametros.append(limite)
       
        return self.executar_query(query, tuple(parametros))
   
    # ========================================================================
    # MÉTODOS UTILITÁRIOS
    # ========================================================================
   
    def limpar_banco(self, confirmar: bool = False):
        """
        CUIDADO: Apaga TODOS os dados das tabelas (mantém estrutura)
       
        Args:
            confirmar: Deve ser True para executar (proteção contra execução acidental)
       
        Exemplo:
            db.limpar_banco(confirmar=True)  # Apaga tudo!
        """
        if not confirmar:
            logger.warning("Operação cancelada. Use confirmar=True para limpar o banco.")
            return
       
        logger.warning("Limpando TODOS os dados do banco...")
       
        queries = [
            "DELETE FROM comentarios_palavras_chave",
            "DELETE FROM palavras_chave",
            "DELETE FROM comentarios_categorias",
            "DELETE FROM comentarios_cerimonias",
            "DELETE FROM comentarios",
            "DELETE FROM autores"
        ]
       
        for query in queries:
            self.executar_query(query, buscar=False)
       
        logger.success("Banco limpo!")
   
    def exportar_para_csv(self, tabela: str, arquivo_saida: str):
        """
        Exporta tabela para arquivo CSV
       
        Args:
            tabela: Nome da tabela
            arquivo_saida: Caminho do arquivo CSV de saída
       
        Exemplo:
            db.exportar_para_csv('comentarios', 'data/comentarios.csv')
        """
        import csv
       
        dados = self.executar_query(f"SELECT * FROM {tabela}")
       
        if not dados:
            logger.warning(f"Tabela {tabela} está vazia")
            return
       
        with open(arquivo_saida, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=dados[0].keys())
            writer.writeheader()
            writer.writerows(dados)
       
        logger.success(f"{len(dados)} registros exportados para {arquivo_saida}")

# SINGLETON - Instância única do gerenciador
db = GerenciadorBancoDados()


# TESTE DO MÓDULO

if __name__ == "__main__":
    logger.info("Testando GerenciadorBancoDados...")
   
    # Teste 1: Estatísticas
    stats = db.obter_estatisticas()
    logger.info(f"Estatísticas: {stats}")
   
    # Teste 2: Inserir autor de teste
    try:
        plataforma_id = db.obter_plataforma_id('StackExchange')
        autor_id = db.inserir_autor(
            nome='usuario_teste',
            plataforma_id=plataforma_id,
            experiencia='intermediario',
            cargo='desenvolvedor'
        )
        logger.info(f"Autor de teste criado: ID {autor_id}")
       
        # Teste 3: Inserir comentário de teste
        comentario_id = db.inserir_comentario({
            'plataforma_id': plataforma_id,
            'externo_id': 'teste_123',
            'fonte_url': 'https://exemplo.com/teste',
            'autor_id': autor_id,
            'conteudo': 'Este é um comentário de teste sobre daily standups.',
            'data_publicacao': datetime.now()
        })
       
        if comentario_id:
            logger.info(f"Comentário de teste criado: ID {comentario_id}")
           
            # Teste 4: Vincular cerimônia
            db.vincular_cerimonia(comentario_id, 'Daily Standup', 0.85)
           
            # Teste 5: Vincular categoria
            db.vincular_categoria(comentario_id, 'duracao_excessiva', 0.90)
           
            # Teste 6: Marcar como processado
            db.marcar_como_processado(comentario_id)
           
            logger.success("Todos os testes passaram!")
        else:
            logger.info("ℹComentário já existia (duplicata)")
   
    except Exception as e:
        logger.error(f"Erro nos testes: {e}")
   
    # Estatísticas finais
    stats = db.obter_estatisticas()
    logger.info(f"Estatísticas finais: {stats}")