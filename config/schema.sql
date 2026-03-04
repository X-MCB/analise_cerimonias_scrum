-- SCHEMA - Análise Cerimonias Scrum
-- Versão: 1.0 
DROP TABLE IF EXISTS comentarios_palavras_chave CASCADE;
DROP TABLE IF EXISTS palavras_chave CASCADE;
DROP TABLE IF EXISTS comentarios_categorias CASCADE;
DROP TABLE IF EXISTS categorias CASCADE;
DROP TABLE IF EXISTS comentarios_cerimonias CASCADE;
DROP TABLE IF EXISTS cerimonias CASCADE;
DROP TABLE IF EXISTS comentarios CASCADE;
DROP TABLE IF EXISTS autores CASCADE;
DROP TABLE IF EXISTS plataformas CASCADE;

-- TABELA: plataformas
CREATE TABLE plataformas (
    plataforma_id SERIAL PRIMARY KEY,
    nome VARCHAR(50) UNIQUE NOT NULL
);

INSERT INTO plataformas (nome) VALUES ('Reddit'), ('StackExchange');

-- TABELA: autores
CREATE TABLE autores (
    autor_id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    plataforma_id INT NOT NULL REFERENCES plataformas(plataforma_id),
    experiencia VARCHAR(50),       
    cargo VARCHAR(50),              
    experiencia_scrum VARCHAR(50),  
    UNIQUE(nome, plataforma_id)
);

CREATE INDEX idx_autores_plataforma ON autores(plataforma_id);

-- TABELA: cerimonias
CREATE TABLE cerimonias (
    cerimonia_id SERIAL PRIMARY KEY,
    nome VARCHAR(100) UNIQUE NOT NULL
);

INSERT INTO cerimonias (nome) VALUES 
('Daily Standup'),
('Sprint Planning'),
('Sprint Review'),
('Sprint Retrospective'),
('Scrum Geral');

-- TABELA: categorias
CREATE TABLE categorias (
    categoria_id SERIAL PRIMARY KEY,
    nome VARCHAR(100) UNIQUE NOT NULL,
    tipo VARCHAR(20) CHECK (tipo IN ('beneficio', 'problema')) NOT NULL
);

INSERT INTO categorias (nome, tipo) VALUES 
('comunicacao', 'beneficio'),
('transparencia', 'beneficio'),
('alinhamento', 'beneficio'),
('colaboracao', 'beneficio'),
('foco', 'beneficio'),
('adaptacao', 'beneficio'),
('produtividade', 'beneficio'),
('identificacao_problemas', 'beneficio'),
('duracao_excessiva', 'problema'),
('baixo_engajamento', 'problema'),
('falta_valor', 'problema'),
('conflito_agenda', 'problema'),
('excesso_informacao', 'problema'),
('microgerenciamento', 'problema'),
('discussoes_fora_topico', 'problema'),
('desafios_remotos', 'problema');

-- TABELA: comentarios
CREATE TABLE comentarios (
    comentario_id SERIAL PRIMARY KEY,
    plataforma_id INT NOT NULL REFERENCES plataformas(plataforma_id),
    externo_id VARCHAR(255) NOT NULL,
    fonte_url TEXT NOT NULL,
    autor_id INT NOT NULL REFERENCES autores(autor_id),
    conteudo TEXT NOT NULL,
    idioma VARCHAR(10) NOT NULL DEFAULT 'en',
    data_publicacao TIMESTAMP NOT NULL,
    coletado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    upvotes INT,
    sentimento VARCHAR(20),       
    sentimento_nota DECIMAL(3,2), 
    processado BOOLEAN DEFAULT FALSE,
    UNIQUE(plataforma_id, externo_id)
);

CREATE INDEX idx_comentarios_plataforma ON comentarios(plataforma_id);
CREATE INDEX idx_comentarios_data ON comentarios(data_publicacao);
CREATE INDEX idx_comentarios_processado ON comentarios(processado);

-- TABELA: comentarios_cerimonias 
CREATE TABLE comentarios_cerimonias (
    comentario_id INT REFERENCES comentarios(comentario_id) ON DELETE CASCADE,
    cerimonia_id INT REFERENCES cerimonias(cerimonia_id),
    confianca DECIMAL(3,2) NOT NULL,
    PRIMARY KEY (comentario_id, cerimonia_id)
);

CREATE INDEX idx_comentarios_cerimonias_cerimonia ON comentarios_cerimonias(cerimonia_id);

-- TABELA: comentarios_categorias (N:N)
CREATE TABLE comentarios_categorias (
    comentario_id INT REFERENCES comentarios(comentario_id) ON DELETE CASCADE,
    categoria_id INT REFERENCES categorias(categoria_id),
    confianca DECIMAL(3,2) NOT NULL,
    PRIMARY KEY (comentario_id, categoria_id)
);

CREATE INDEX idx_comentarios_categorias_categoria ON comentarios_categorias(categoria_id);

-- TABELA: palavras_chave
CREATE TABLE palavras_chave (
    palavra_chave_id SERIAL PRIMARY KEY,
    palavra VARCHAR(100) UNIQUE NOT NULL
);

-- TABELA: comentarios_palavras_chave 
CREATE TABLE comentarios_palavras_chave (
    comentario_id INT REFERENCES comentarios(comentario_id) ON DELETE CASCADE,
    palavra_chave_id INT REFERENCES palavras_chave(palavra_chave_id),
    PRIMARY KEY (comentario_id, palavra_chave_id)
);

-- View Cerimonia
CREATE VIEW vw_resumo_cerimonias AS
SELECT 
    c.nome AS cerimonia,
    COUNT(DISTINCT com.comentario_id) AS total_comentarios,
    ROUND(AVG(com.sentimento_nota)::numeric, 2) AS sentimento_medio,
    COUNT(CASE WHEN com.sentimento = 'positivo' THEN 1 END) AS positivos,
    COUNT(CASE WHEN com.sentimento = 'negativo' THEN 1 END) AS negativos
FROM cerimonias c
LEFT JOIN comentarios_cerimonias cc ON c.cerimonia_id = cc.cerimonia_id
LEFT JOIN comentarios com ON cc.comentario_id = com.comentario_id
WHERE (com.processado = TRUE OR com.processado IS NULL) AND (cc.confianca > 0.70 OR cc.confianca IS NULL)
GROUP BY c.nome;

-- View Problemas
CREATE VIEW vw_principais_problemas AS
SELECT 
    cer.nome AS cerimonia,
    cat.nome AS problema,
    COUNT(*) AS frequencia,
    ROUND(AVG(com.sentimento_nota)::numeric, 2) AS sentimento_medio
FROM cerimonias cer
JOIN comentarios_cerimonias ccer ON cer.cerimonia_id = ccer.cerimonia_id
JOIN comentarios com ON ccer.comentario_id = com.comentario_id
JOIN comentarios_categorias ccat ON com.comentario_id = ccat.comentario_id
JOIN categorias cat ON ccat.categoria_id = cat.categoria_id
WHERE cat.tipo = 'problema' AND ccer.confianca > 0.70
GROUP BY cer.nome, cat.nome
ORDER BY frequencia DESC;

SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
ORDER BY table_name;