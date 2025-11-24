-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Tempo de geração: 24/11/2025 às 12:21
-- Versão do servidor: 10.4.32-MariaDB
-- Versão do PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Banco de dados: `lanchonete_dona_marta`
--

-- --------------------------------------------------------

--
-- Estrutura para tabela `auditoria`
--

CREATE TABLE `auditoria` (
  `id_auditoria` bigint(20) NOT NULL,
  `id_usuario` int(11) DEFAULT NULL,
  `tabela_afetada` varchar(50) NOT NULL,
  `id_registro` int(11) DEFAULT NULL,
  `acao` enum('INSERT','UPDATE','DELETE') NOT NULL,
  `dados_anteriores` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`dados_anteriores`)),
  `dados_novos` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`dados_novos`)),
  `endereco_ip` varchar(45) DEFAULT NULL,
  `user_agent` text DEFAULT NULL,
  `data_hora_acao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Log de auditoria do sistema';

-- --------------------------------------------------------

--
-- Estrutura para tabela `caixa`
--

CREATE TABLE `caixa` (
  `id_caixa` int(11) NOT NULL,
  `id_usuario_abertura` int(11) NOT NULL,
  `id_usuario_fechamento` int(11) DEFAULT NULL,
  `data_hora_abertura` timestamp NOT NULL DEFAULT current_timestamp(),
  `data_hora_fechamento` timestamp NULL DEFAULT NULL,
  `valor_inicial` decimal(10,2) NOT NULL DEFAULT 0.00,
  `valor_vendas` decimal(10,2) DEFAULT 0.00,
  `valor_retiradas` decimal(10,2) DEFAULT 0.00,
  `valor_suprimentos` decimal(10,2) DEFAULT 0.00,
  `valor_esperado` decimal(10,2) GENERATED ALWAYS AS (`valor_inicial` + `valor_vendas` - `valor_retiradas` + `valor_suprimentos`) STORED,
  `valor_informado` decimal(10,2) DEFAULT NULL,
  `diferenca` decimal(10,2) GENERATED ALWAYS AS (`valor_informado` - (`valor_inicial` + `valor_vendas` - `valor_retiradas` + `valor_suprimentos`)) STORED,
  `status_caixa` enum('aberto','fechado') DEFAULT 'aberto',
  `observacoes` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Controle de caixa';

-- --------------------------------------------------------

--
-- Estrutura para tabela `categorias`
--

CREATE TABLE `categorias` (
  `id_categoria` int(11) NOT NULL,
  `nome_categoria` varchar(50) NOT NULL,
  `descricao` text DEFAULT NULL,
  `ativo` tinyint(1) NOT NULL DEFAULT 1,
  `ordem_exibicao` int(11) DEFAULT 0,
  `data_criacao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Categorias de produtos';

-- --------------------------------------------------------

--
-- Estrutura para tabela `compras`
--

CREATE TABLE `compras` (
  `id_compra` int(11) NOT NULL,
  `id_fornecedor` int(11) NOT NULL,
  `id_usuario` int(11) NOT NULL,
  `numero_nota_fiscal` varchar(50) DEFAULT NULL,
  `data_compra` date NOT NULL,
  `data_entrega` date DEFAULT NULL,
  `valor_total` decimal(10,2) NOT NULL,
  `status_compra` enum('pedido','recebido','cancelado') DEFAULT 'pedido',
  `forma_pagamento` varchar(50) DEFAULT NULL,
  `observacoes` text DEFAULT NULL,
  `data_criacao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Compras realizadas';

--
-- Acionadores `compras`
--
DELIMITER $$
CREATE TRIGGER `trg_compras_after_update` AFTER UPDATE ON `compras` FOR EACH ROW BEGIN
    IF NEW.status_compra = 'recebido' AND OLD.status_compra = 'pedido' THEN
        UPDATE produtos p
        INNER JOIN itens_compra ic ON p.id_produto = ic.id_produto
        SET p.estoque_atual = p.estoque_atual + ic.quantidade
        WHERE ic.id_compra = NEW.id_compra;
        
        -- Registrar movimentação
        INSERT INTO movimentacoes_estoque 
            (id_produto, id_usuario, tipo_movimentacao, quantidade, estoque_anterior, estoque_novo, motivo, custo_unitario, valor_total)
        SELECT 
            ic.id_produto,
            NEW.id_usuario,
            'entrada',
            ic.quantidade,
            p.estoque_atual - ic.quantidade,
            p.estoque_atual,
            CONCAT('Compra NF: ', NEW.numero_nota_fiscal),
            ic.preco_unitario,
            ic.subtotal
        FROM itens_compra ic
        INNER JOIN produtos p ON ic.id_produto = p.id_produto
        WHERE ic.id_compra = NEW.id_compra;
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `configuracoes`
--

CREATE TABLE `configuracoes` (
  `id_config` int(11) NOT NULL,
  `chave_config` varchar(100) NOT NULL,
  `valor_config` text DEFAULT NULL,
  `descricao` varchar(255) DEFAULT NULL,
  `tipo_dado` enum('string','integer','decimal','boolean','json') DEFAULT 'string',
  `data_atualizacao` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Configurações do sistema';

-- --------------------------------------------------------

--
-- Estrutura para tabela `fornecedores`
--

CREATE TABLE `fornecedores` (
  `id_fornecedor` int(11) NOT NULL,
  `nome_fornecedor` varchar(100) NOT NULL,
  `nome_fantasia` varchar(100) DEFAULT NULL,
  `cnpj` varchar(18) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `email` varchar(100) DEFAULT NULL,
  `endereco` varchar(200) DEFAULT NULL,
  `cidade` varchar(100) DEFAULT NULL,
  `estado` char(2) DEFAULT NULL,
  `cep` varchar(10) DEFAULT NULL,
  `contato_responsavel` varchar(100) DEFAULT NULL,
  `observacoes` text DEFAULT NULL,
  `ativo` tinyint(1) DEFAULT 1,
  `data_criacao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Fornecedores de produtos';

-- --------------------------------------------------------

--
-- Estrutura para tabela `itens_compra`
--

CREATE TABLE `itens_compra` (
  `id_item_compra` int(11) NOT NULL,
  `id_compra` int(11) NOT NULL,
  `id_produto` int(11) NOT NULL,
  `quantidade` decimal(10,3) NOT NULL,
  `preco_unitario` decimal(10,2) NOT NULL,
  `subtotal` decimal(10,2) GENERATED ALWAYS AS (`quantidade` * `preco_unitario`) STORED,
  `data_validade` date DEFAULT NULL,
  `lote` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Itens de cada compra';

-- --------------------------------------------------------

--
-- Estrutura para tabela `itens_pedido`
--

CREATE TABLE `itens_pedido` (
  `id_item_pedido` int(11) NOT NULL,
  `id_pedido` int(11) NOT NULL COMMENT 'Pedido ao qual o item pertence',
  `id_item_venda` int(11) NOT NULL COMMENT 'Item da venda original (referência)',
  `id_produto` int(11) NOT NULL COMMENT 'Produto do pedido',
  `nome_produto_snapshot` varchar(100) NOT NULL COMMENT 'Nome do produto no momento do pedido',
  `quantidade` decimal(10,3) NOT NULL DEFAULT 1.000 COMMENT 'Quantidade solicitada',
  `observacoes_item` varchar(255) DEFAULT NULL COMMENT 'Observações específicas do item',
  `status_preparo` enum('pendente','em_preparo','pronto','entregue') NOT NULL DEFAULT 'pendente' COMMENT 'Status de preparo do item',
  `id_usuario_cozinha` int(11) DEFAULT NULL COMMENT 'Cozinheiro que está preparando o item',
  `data_hora_inicio_preparo` timestamp NULL DEFAULT NULL COMMENT 'Quando começou a preparar',
  `data_hora_pronto` timestamp NULL DEFAULT NULL COMMENT 'Quando ficou pronto',
  `data_hora_entregue` timestamp NULL DEFAULT NULL COMMENT 'Quando foi entregue',
  `tempo_estimado_preparo` int(11) DEFAULT NULL COMMENT 'Tempo estimado em minutos',
  `prioridade_item` enum('normal','alta','urgente') NOT NULL DEFAULT 'normal' COMMENT 'Prioridade do item'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Itens de cada pedido';

--
-- Acionadores `itens_pedido`
--
DELIMITER $$
CREATE TRIGGER `trg_itens_pedido_after_update_atualizar_pedido` AFTER UPDATE ON `itens_pedido` FOR EACH ROW BEGIN
    DECLARE total_itens INT;
    DECLARE itens_pendentes INT;
    DECLARE itens_em_preparo INT;
    DECLARE itens_prontos INT;
    DECLARE itens_entregues INT;
    DECLARE novo_status VARCHAR(20);
    
    -- Contar itens por status
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN status_preparo = 'pendente' THEN 1 ELSE 0 END) as pendentes,
        SUM(CASE WHEN status_preparo = 'em_preparo' THEN 1 ELSE 0 END) as em_preparo,
        SUM(CASE WHEN status_preparo = 'pronto' THEN 1 ELSE 0 END) as prontos,
        SUM(CASE WHEN status_preparo = 'entregue' THEN 1 ELSE 0 END) as entregues
    INTO total_itens, itens_pendentes, itens_em_preparo, itens_prontos, itens_entregues
    FROM itens_pedido
    WHERE id_pedido = NEW.id_pedido;
    
    -- Determinar novo status do pedido
    IF itens_entregues = total_itens THEN
        SET novo_status = 'entregue';
    ELSEIF itens_prontos > 0 AND (itens_pendentes = 0 AND itens_em_preparo = 0) THEN
        SET novo_status = 'pronto';
    ELSEIF itens_em_preparo > 0 OR itens_prontos > 0 THEN
        SET novo_status = 'em_preparo';
    ELSE
        SET novo_status = 'pendente';
    END IF;
    
    -- Atualizar status do pedido se mudou
    UPDATE pedidos
    SET status_pedido = novo_status
    WHERE id_pedido = NEW.id_pedido
        AND status_pedido != novo_status;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_itens_pedido_status_update` BEFORE UPDATE ON `itens_pedido` FOR EACH ROW BEGIN
    -- Se mudou para 'em_preparo', registrar início
    IF NEW.status_preparo = 'em_preparo' AND OLD.status_preparo != 'em_preparo' THEN
        SET NEW.data_hora_inicio_preparo = NOW();
    END IF;
    
    -- Se mudou para 'pronto', registrar quando ficou pronto
    IF NEW.status_preparo = 'pronto' AND OLD.status_preparo != 'pronto' THEN
        SET NEW.data_hora_pronto = NOW();
    END IF;
    
    -- Se mudou para 'entregue', registrar quando foi entregue
    IF NEW.status_preparo = 'entregue' AND OLD.status_preparo != 'entregue' THEN
        SET NEW.data_hora_entregue = NOW();
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `itens_venda`
--

CREATE TABLE `itens_venda` (
  `id_item_venda` int(11) NOT NULL,
  `id_venda` int(11) NOT NULL,
  `id_produto` int(11) NOT NULL,
  `nome_produto_snapshot` varchar(100) NOT NULL,
  `quantidade` decimal(10,3) NOT NULL DEFAULT 1.000,
  `preco_unitario` decimal(10,2) NOT NULL,
  `desconto_item` decimal(10,2) DEFAULT 0.00,
  `subtotal_item` decimal(10,2) GENERATED ALWAYS AS (`quantidade` * `preco_unitario` - `desconto_item`) STORED,
  `observacoes` varchar(255) DEFAULT NULL,
  `status_preparo` enum('pendente','em_preparo','pronto','entregue') DEFAULT 'pendente' COMMENT 'Status de preparo do item na cozinha',
  `id_usuario_cozinha` int(11) DEFAULT NULL COMMENT 'ID do usuário da cozinha que está preparando o item',
  `data_hora_inicio_preparo` timestamp NULL DEFAULT NULL COMMENT 'Data/hora em que o preparo foi iniciado',
  `data_hora_pronto` timestamp NULL DEFAULT NULL COMMENT 'Data/hora em que o item ficou pronto',
  `data_hora_entregue` timestamp NULL DEFAULT NULL COMMENT 'Data/hora em que o item foi entregue ao atendente'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Itens de cada venda';

--
-- Acionadores `itens_venda`
--
DELIMITER $$
CREATE TRIGGER `trg_itens_venda_after_insert_criar_pedido` AFTER INSERT ON `itens_venda` FOR EACH ROW BEGIN
    DECLARE pedido_existente INT;
    DECLARE venda_status VARCHAR(20);
    DECLARE venda_usuario INT;
    DECLARE venda_cliente VARCHAR(100);
    DECLARE venda_observacoes TEXT;
    DECLARE novo_pedido_id INT;
    
    -- Buscar informações da venda
    SELECT status_venda, id_usuario, nome_cliente, observacoes
    INTO venda_status, venda_usuario, venda_cliente, venda_observacoes
    FROM vendas
    WHERE id_venda = NEW.id_venda;
    
    -- Só criar pedido se venda estiver aberta
    IF venda_status = 'aberta' THEN
        -- Verificar se já existe pedido para esta venda
        SELECT id_pedido INTO pedido_existente
        FROM pedidos
        WHERE id_venda = NEW.id_venda
        LIMIT 1;
        
        -- Se não existe pedido, criar um novo
        IF pedido_existente IS NULL THEN
            INSERT INTO pedidos (
                id_venda,
                id_usuario_atendente,
                nome_cliente,
                observacoes,
                status_pedido
            ) VALUES (
                NEW.id_venda,
                venda_usuario,
                venda_cliente,
                venda_observacoes,
                'pendente'
            );
            
            SET novo_pedido_id = LAST_INSERT_ID();
        ELSE
            SET novo_pedido_id = pedido_existente;
        END IF;
        
        -- Criar item do pedido
        INSERT INTO itens_pedido (
            id_pedido,
            id_item_venda,
            id_produto,
            nome_produto_snapshot,
            quantidade,
            observacoes_item,
            status_preparo
        ) VALUES (
            novo_pedido_id,
            NEW.id_item_venda,
            NEW.id_produto,
            NEW.nome_produto_snapshot,
            NEW.quantidade,
            NEW.observacoes,
            'pendente'
        );
    END IF;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_itens_venda_status_preparo` BEFORE UPDATE ON `itens_venda` FOR EACH ROW BEGIN
    -- Se mudou para 'em_preparo', registrar início
    IF NEW.status_preparo = 'em_preparo' AND OLD.status_preparo != 'em_preparo' THEN
        SET NEW.data_hora_inicio_preparo = NOW();
    END IF;
    
    -- Se mudou para 'pronto', registrar quando ficou pronto
    IF NEW.status_preparo = 'pronto' AND OLD.status_preparo != 'pronto' THEN
        SET NEW.data_hora_pronto = NOW();
    END IF;
    
    -- Se mudou para 'entregue', registrar quando foi entregue
    IF NEW.status_preparo = 'entregue' AND OLD.status_preparo != 'entregue' THEN
        SET NEW.data_hora_entregue = NOW();
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `metas_vendas`
--

CREATE TABLE `metas_vendas` (
  `id_meta` int(11) NOT NULL,
  `mes` int(11) NOT NULL,
  `ano` int(11) NOT NULL,
  `meta_faturamento` decimal(10,2) NOT NULL,
  `meta_quantidade_vendas` int(11) DEFAULT NULL,
  `meta_ticket_medio` decimal(10,2) DEFAULT NULL,
  `data_criacao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Metas de vendas mensais';

-- --------------------------------------------------------

--
-- Estrutura para tabela `movimentacoes_caixa`
--

CREATE TABLE `movimentacoes_caixa` (
  `id_movimentacao_caixa` int(11) NOT NULL,
  `id_caixa` int(11) NOT NULL,
  `id_usuario` int(11) NOT NULL,
  `tipo_movimentacao` enum('suprimento','sangria') NOT NULL,
  `valor` decimal(10,2) NOT NULL,
  `motivo` varchar(255) DEFAULT NULL,
  `data_hora_movimentacao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Sangrias e suprimentos';

--
-- Acionadores `movimentacoes_caixa`
--
DELIMITER $$
CREATE TRIGGER `trg_movimentacoes_caixa_after_insert` AFTER INSERT ON `movimentacoes_caixa` FOR EACH ROW BEGIN
    IF NEW.tipo_movimentacao = 'suprimento' THEN
        UPDATE caixa
        SET valor_suprimentos = valor_suprimentos + NEW.valor
        WHERE id_caixa = NEW.id_caixa;
    ELSEIF NEW.tipo_movimentacao = 'sangria' THEN
        UPDATE caixa
        SET valor_retiradas = valor_retiradas + NEW.valor
        WHERE id_caixa = NEW.id_caixa;
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `movimentacoes_estoque`
--

CREATE TABLE `movimentacoes_estoque` (
  `id_movimentacao` int(11) NOT NULL,
  `id_produto` int(11) NOT NULL,
  `id_usuario` int(11) NOT NULL,
  `tipo_movimentacao` enum('entrada','saida','ajuste','perda','venda') NOT NULL,
  `quantidade` decimal(10,3) NOT NULL,
  `estoque_anterior` int(11) NOT NULL,
  `estoque_novo` int(11) NOT NULL,
  `motivo` varchar(255) DEFAULT NULL,
  `numero_documento` varchar(50) DEFAULT NULL,
  `data_validade` date DEFAULT NULL,
  `custo_unitario` decimal(10,2) DEFAULT NULL,
  `valor_total` decimal(10,2) DEFAULT NULL,
  `id_venda` int(11) DEFAULT NULL,
  `data_hora_movimentacao` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Histórico de movimentações de estoque';

-- --------------------------------------------------------

--
-- Estrutura para tabela `pedidos`
--

CREATE TABLE `pedidos` (
  `id_pedido` int(11) NOT NULL,
  `id_venda` int(11) NOT NULL COMMENT 'Venda associada ao pedido',
  `numero_pedido` varchar(20) NOT NULL COMMENT 'Número único do pedido (ex: PED000001)',
  `data_hora_pedido` timestamp NOT NULL DEFAULT current_timestamp() COMMENT 'Data/hora em que o pedido foi criado',
  `id_usuario_atendente` int(11) NOT NULL COMMENT 'Atendente que criou o pedido',
  `nome_cliente` varchar(100) DEFAULT NULL COMMENT 'Nome do cliente (se informado)',
  `observacoes` text DEFAULT NULL COMMENT 'Observações gerais do pedido',
  `status_pedido` enum('pendente','em_preparo','pronto','entregue','cancelado') NOT NULL DEFAULT 'pendente' COMMENT 'Status geral do pedido',
  `prioridade` enum('normal','alta','urgente') NOT NULL DEFAULT 'normal' COMMENT 'Prioridade do pedido',
  `data_hora_inicio_preparo` timestamp NULL DEFAULT NULL COMMENT 'Quando começou a preparação',
  `data_hora_pronto` timestamp NULL DEFAULT NULL COMMENT 'Quando ficou pronto',
  `data_hora_entregue` timestamp NULL DEFAULT NULL COMMENT 'Quando foi entregue',
  `id_usuario_cozinha_responsavel` int(11) DEFAULT NULL COMMENT 'Cozinheiro responsável pelo pedido',
  `tempo_estimado_preparo` int(11) DEFAULT NULL COMMENT 'Tempo estimado em minutos',
  `tempo_real_preparo` int(11) GENERATED ALWAYS AS (case when `data_hora_pronto` is not null and `data_hora_inicio_preparo` is not null then timestampdiff(MINUTE,`data_hora_inicio_preparo`,`data_hora_pronto`) else NULL end) STORED COMMENT 'Tempo real de preparo em minutos'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Pedidos para cozinha (separado de vendas)';

--
-- Acionadores `pedidos`
--
DELIMITER $$
CREATE TRIGGER `trg_pedidos_before_insert` BEFORE INSERT ON `pedidos` FOR EACH ROW BEGIN
    DECLARE ultimo_numero INT;
    DECLARE novo_numero VARCHAR(20);
    
    -- Buscar último número do dia
    SELECT COALESCE(MAX(CAST(SUBSTRING(numero_pedido, 4) AS UNSIGNED)), 0) INTO ultimo_numero
    FROM pedidos
    WHERE DATE(data_hora_pedido) = DATE(NOW());
    
    -- Gerar novo número: PED + 6 dígitos (ex: PED000001)
    SET novo_numero = CONCAT('PED', LPAD(ultimo_numero + 1, 6, '0'));
    SET NEW.numero_pedido = novo_numero;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_pedidos_status_update` BEFORE UPDATE ON `pedidos` FOR EACH ROW BEGIN
    -- Se mudou para 'em_preparo', registrar início
    IF NEW.status_pedido = 'em_preparo' AND OLD.status_pedido != 'em_preparo' THEN
        SET NEW.data_hora_inicio_preparo = NOW();
    END IF;
    
    -- Se mudou para 'pronto', registrar quando ficou pronto
    IF NEW.status_pedido = 'pronto' AND OLD.status_pedido != 'pronto' THEN
        SET NEW.data_hora_pronto = NOW();
    END IF;
    
    -- Se mudou para 'entregue', registrar quando foi entregue
    IF NEW.status_pedido = 'entregue' AND OLD.status_pedido != 'entregue' THEN
        SET NEW.data_hora_entregue = NOW();
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `produtos`
--

CREATE TABLE `produtos` (
  `id_produto` int(11) NOT NULL,
  `id_categoria` int(11) NOT NULL,
  `codigo_barras` varchar(50) DEFAULT NULL,
  `nome_produto` varchar(100) NOT NULL,
  `descricao` text DEFAULT NULL,
  `preco_custo` decimal(10,2) NOT NULL DEFAULT 0.00,
  `preco_venda` decimal(10,2) NOT NULL,
  `margem_lucro` decimal(5,2) GENERATED ALWAYS AS (case when `preco_custo` > 0 then (`preco_venda` - `preco_custo`) / `preco_custo` * 100 else 0 end) STORED,
  `unidade_medida` enum('unidade','kg','litro','ml','g') DEFAULT 'unidade',
  `estoque_minimo` int(11) DEFAULT 10,
  `estoque_atual` int(11) NOT NULL DEFAULT 0,
  `controla_estoque` tinyint(1) DEFAULT 1,
  `perecivel` tinyint(1) DEFAULT 0,
  `dias_validade` int(11) DEFAULT NULL,
  `imagem_url` varchar(255) DEFAULT NULL,
  `ativo` tinyint(1) NOT NULL DEFAULT 1,
  `destaque` tinyint(1) DEFAULT 0,
  `data_criacao` timestamp NOT NULL DEFAULT current_timestamp(),
  `data_atualizacao` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Produtos da lanchonete';

-- --------------------------------------------------------

--
-- Estrutura para tabela `usuarios`
--

CREATE TABLE `usuarios` (
  `id_usuario` int(11) NOT NULL,
  `nome_completo` varchar(100) NOT NULL,
  `email` varchar(100) NOT NULL,
  `senha_hash` varchar(255) NOT NULL,
  `cargo` enum('proprietario','gerente','atendente','cozinha') NOT NULL DEFAULT 'atendente',
  `ativo` tinyint(1) NOT NULL DEFAULT 1,
  `data_criacao` timestamp NOT NULL DEFAULT current_timestamp(),
  `data_atualizacao` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  `ultimo_acesso` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Usuários do sistema';

--
-- Acionadores `usuarios`
--
DELIMITER $$
CREATE TRIGGER `trg_usuarios_ultimo_acesso` BEFORE UPDATE ON `usuarios` FOR EACH ROW BEGIN
    IF NEW.email != OLD.email OR NEW.senha_hash != OLD.senha_hash THEN
        SET NEW.ultimo_acesso = NOW();
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `vendas`
--

CREATE TABLE `vendas` (
  `id_venda` int(11) NOT NULL,
  `numero_venda` varchar(20) NOT NULL,
  `id_usuario` int(11) NOT NULL,
  `data_hora_venda` timestamp NOT NULL DEFAULT current_timestamp(),
  `subtotal` decimal(10,2) NOT NULL DEFAULT 0.00,
  `desconto` decimal(10,2) DEFAULT 0.00,
  `valor_total` decimal(10,2) NOT NULL,
  `forma_pagamento` enum('dinheiro','debito','credito','pix','vale') NOT NULL,
  `status_venda` enum('aberta','finalizada','cancelada') DEFAULT 'aberta',
  `nome_cliente` varchar(100) DEFAULT NULL,
  `cpf_cliente` varchar(14) DEFAULT NULL,
  `observacoes` text DEFAULT NULL,
  `data_cancelamento` timestamp NULL DEFAULT NULL,
  `motivo_cancelamento` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Cabeçalho das vendas';

--
-- Acionadores `vendas`
--
DELIMITER $$
CREATE TRIGGER `trg_atualizar_caixa_venda` AFTER UPDATE ON `vendas` FOR EACH ROW BEGIN
    IF NEW.status_venda = 'finalizada' AND OLD.status_venda = 'aberta' THEN
        UPDATE caixa
        SET valor_vendas = valor_vendas + NEW.valor_total
        WHERE status_caixa = 'aberto'
        ORDER BY data_hora_abertura DESC
        LIMIT 1;
    END IF;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_vendas_after_update` AFTER UPDATE ON `vendas` FOR EACH ROW BEGIN
    IF NEW.status_venda = 'finalizada' AND OLD.status_venda = 'aberta' THEN
        -- Atualizar estoque de cada item da venda
        UPDATE produtos p
        INNER JOIN itens_venda iv ON p.id_produto = iv.id_produto
        SET p.estoque_atual = p.estoque_atual - iv.quantidade
        WHERE iv.id_venda = NEW.id_venda AND p.controla_estoque = TRUE;
        
        -- Registrar movimentação de estoque
        INSERT INTO movimentacoes_estoque 
            (id_produto, id_usuario, tipo_movimentacao, quantidade, estoque_anterior, estoque_novo, id_venda, motivo)
        SELECT 
            iv.id_produto,
            NEW.id_usuario,
            'venda',
            iv.quantidade,
            p.estoque_atual + iv.quantidade,
            p.estoque_atual,
            NEW.id_venda,
            CONCAT('Venda ', NEW.numero_venda)
        FROM itens_venda iv
        INNER JOIN produtos p ON iv.id_produto = p.id_produto
        WHERE iv.id_venda = NEW.id_venda AND p.controla_estoque = TRUE;
    END IF;
    
    -- Reverter estoque se venda cancelada
    IF NEW.status_venda = 'cancelada' AND OLD.status_venda = 'finalizada' THEN
        UPDATE produtos p
        INNER JOIN itens_venda iv ON p.id_produto = iv.id_produto
        SET p.estoque_atual = p.estoque_atual + iv.quantidade
        WHERE iv.id_venda = NEW.id_venda AND p.controla_estoque = TRUE;
    END IF;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_vendas_after_update_cancelar_pedido` AFTER UPDATE ON `vendas` FOR EACH ROW BEGIN
    -- Se venda foi cancelada, cancelar pedido também
    IF NEW.status_venda = 'cancelada' AND OLD.status_venda != 'cancelada' THEN
        UPDATE pedidos
        SET status_pedido = 'cancelado'
        WHERE id_venda = NEW.id_venda
            AND status_pedido != 'cancelado';
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_dashboard_hoje`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_dashboard_hoje` (
`vendas_hoje` bigint(21)
,`faturamento_hoje` decimal(32,2)
,`ticket_medio_hoje` decimal(14,6)
,`produtos_estoque_baixo` bigint(21)
,`vendas_abertas` bigint(21)
,`status_caixa_atual` varchar(7)
,`total_caixa_aberto` decimal(10,2)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_historico_caixas`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_historico_caixas` (
`id_caixa` int(11)
,`data_hora_abertura` timestamp
,`data_hora_fechamento` timestamp
,`usuario_abertura` varchar(100)
,`usuario_fechamento` varchar(100)
,`valor_inicial` decimal(10,2)
,`valor_vendas` decimal(10,2)
,`valor_retiradas` decimal(10,2)
,`valor_suprimentos` decimal(10,2)
,`valor_esperado` decimal(10,2)
,`valor_informado` decimal(10,2)
,`diferenca` decimal(10,2)
,`status_diferenca` varchar(7)
,`status_caixa` enum('aberto','fechado')
,`horas_operacao` bigint(21)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_historico_estoque`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_historico_estoque` (
`id_movimentacao` int(11)
,`nome_produto` varchar(100)
,`usuario` varchar(100)
,`tipo_movimentacao` enum('entrada','saida','ajuste','perda','venda')
,`quantidade` decimal(10,3)
,`estoque_anterior` int(11)
,`estoque_novo` int(11)
,`motivo` varchar(255)
,`data_hora_movimentacao` timestamp
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_itens_cozinha_pendentes`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_itens_cozinha_pendentes` (
`id_item_venda` int(11)
,`id_venda` int(11)
,`numero_venda` varchar(20)
,`id_produto` int(11)
,`nome_produto_snapshot` varchar(100)
,`quantidade` decimal(10,3)
,`observacoes_item` varchar(255)
,`observacoes_venda` text
,`status_preparo` enum('pendente','em_preparo','pronto','entregue')
,`id_usuario_cozinha` int(11)
,`cozinheiro_nome` varchar(100)
,`data_hora_inicio_preparo` timestamp
,`data_hora_pronto` timestamp
,`data_hora_entregue` timestamp
,`data_hora_venda` timestamp
,`minutos_espera` bigint(21)
,`id_categoria` int(11)
,`nome_categoria` varchar(50)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_itens_pedido_pendentes`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_itens_pedido_pendentes` (
`id_item_pedido` int(11)
,`id_pedido` int(11)
,`numero_pedido` varchar(20)
,`id_item_venda` int(11)
,`id_produto` int(11)
,`nome_produto_snapshot` varchar(100)
,`quantidade` decimal(10,3)
,`observacoes_item` varchar(255)
,`observacoes_pedido` text
,`status_preparo` enum('pendente','em_preparo','pronto','entregue')
,`id_usuario_cozinha` int(11)
,`cozinheiro_nome` varchar(100)
,`data_hora_inicio_preparo` timestamp
,`data_hora_pronto` timestamp
,`data_hora_entregue` timestamp
,`data_hora_pedido` timestamp
,`minutos_espera` bigint(21)
,`prioridade_pedido` enum('normal','alta','urgente')
,`prioridade_item` enum('normal','alta','urgente')
,`id_categoria` int(11)
,`nome_categoria` varchar(50)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_metas_vs_realizado`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_metas_vs_realizado` (
`mes` int(11)
,`ano` int(11)
,`meta_faturamento` decimal(10,2)
,`meta_quantidade_vendas` int(11)
,`meta_ticket_medio` decimal(10,2)
,`faturamento_realizado` decimal(32,2)
,`vendas_realizadas` bigint(21)
,`ticket_medio_realizado` decimal(14,6)
,`percentual_meta_faturamento` decimal(38,2)
,`percentual_meta_vendas` decimal(26,2)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_pedidos_cozinha`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_pedidos_cozinha` (
`id_venda` int(11)
,`numero_venda` varchar(20)
,`data_hora_venda` timestamp
,`nome_cliente` varchar(100)
,`observacoes_venda` text
,`total_itens` bigint(21)
,`itens_pendentes` bigint(21)
,`itens_em_preparo` bigint(21)
,`itens_prontos` bigint(21)
,`itens_entregues` bigint(21)
,`atendente_nome` varchar(100)
,`minutos_espera` bigint(21)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_pedidos_cozinha_otimizada`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_pedidos_cozinha_otimizada` (
`id_pedido` int(11)
,`numero_pedido` varchar(20)
,`id_venda` int(11)
,`numero_venda` varchar(20)
,`data_hora_pedido` timestamp
,`nome_cliente` varchar(100)
,`observacoes` text
,`status_pedido` enum('pendente','em_preparo','pronto','entregue','cancelado')
,`prioridade` enum('normal','alta','urgente')
,`data_hora_inicio_preparo` timestamp
,`data_hora_pronto` timestamp
,`tempo_estimado_preparo` int(11)
,`tempo_real_preparo` int(11)
,`minutos_espera` bigint(21)
,`total_itens` bigint(21)
,`itens_pendentes` bigint(21)
,`itens_em_preparo` bigint(21)
,`itens_prontos` bigint(21)
,`itens_entregues` bigint(21)
,`atendente_nome` varchar(100)
,`cozinheiro_responsavel` varchar(100)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_performance_vendedores`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_performance_vendedores` (
`id_usuario` int(11)
,`nome_completo` varchar(100)
,`cargo` enum('proprietario','gerente','atendente','cozinha')
,`total_vendas` bigint(21)
,`faturamento_total` decimal(32,2)
,`ticket_medio` decimal(14,6)
,`maior_venda` decimal(10,2)
,`primeira_venda` timestamp
,`ultima_venda` timestamp
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_produtos_estoque_baixo`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_produtos_estoque_baixo` (
`id_produto` int(11)
,`nome_produto` varchar(100)
,`nome_categoria` varchar(50)
,`estoque_atual` int(11)
,`estoque_minimo` int(11)
,`quantidade_repor` bigint(12)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_produtos_mais_vendidos`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_produtos_mais_vendidos` (
`id_produto` int(11)
,`nome_produto` varchar(100)
,`nome_categoria` varchar(50)
,`quantidade_vendida` decimal(32,3)
,`faturamento_total` decimal(32,2)
,`numero_vendas` bigint(21)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_produtos_vencimento_proximo`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_produtos_vencimento_proximo` (
`id_produto` int(11)
,`nome_produto` varchar(100)
,`nome_categoria` varchar(50)
,`estoque_atual` int(11)
,`data_validade` date
,`dias_para_vencer` int(7)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_ranking_categorias`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_ranking_categorias` (
`id_categoria` int(11)
,`nome_categoria` varchar(50)
,`total_vendas` bigint(21)
,`quantidade_vendida` decimal(32,3)
,`faturamento_total` decimal(32,2)
,`preco_medio` decimal(14,6)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_resumo_vendas_dia`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_resumo_vendas_dia` (
`data_venda` date
,`total_vendas` bigint(21)
,`faturamento_total` decimal(32,2)
,`ticket_medio` decimal(14,6)
,`total_dinheiro` decimal(32,2)
,`total_debito` decimal(32,2)
,`total_credito` decimal(32,2)
,`total_pix` decimal(32,2)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_vendas_por_dia_semana`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_vendas_por_dia_semana` (
`dia_semana` varchar(9)
,`numero_dia` int(1)
,`total_vendas` bigint(21)
,`faturamento` decimal(32,2)
,`ticket_medio` decimal(14,6)
);

-- --------------------------------------------------------

--
-- Estrutura stand-in para view `vw_vendas_por_hora`
-- (Veja abaixo para a visão atual)
--
CREATE TABLE `vw_vendas_por_hora` (
`hora` int(2)
,`total_vendas` bigint(21)
,`faturamento` decimal(32,2)
,`ticket_medio` decimal(14,6)
);

-- --------------------------------------------------------

--
-- Estrutura para view `vw_dashboard_hoje`
--
DROP TABLE IF EXISTS `vw_dashboard_hoje`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_dashboard_hoje`  AS SELECT (select count(0) from `vendas` where cast(`vendas`.`data_hora_venda` as date) = curdate() and `vendas`.`status_venda` = 'finalizada') AS `vendas_hoje`, (select coalesce(sum(`vendas`.`valor_total`),0) from `vendas` where cast(`vendas`.`data_hora_venda` as date) = curdate() and `vendas`.`status_venda` = 'finalizada') AS `faturamento_hoje`, (select coalesce(avg(`vendas`.`valor_total`),0) from `vendas` where cast(`vendas`.`data_hora_venda` as date) = curdate() and `vendas`.`status_venda` = 'finalizada') AS `ticket_medio_hoje`, (select count(0) from `produtos` where `produtos`.`estoque_atual` <= `produtos`.`estoque_minimo` and `produtos`.`controla_estoque` = 1 and `produtos`.`ativo` = 1) AS `produtos_estoque_baixo`, (select count(0) from `vendas` where cast(`vendas`.`data_hora_venda` as date) = curdate() and `vendas`.`status_venda` = 'aberta') AS `vendas_abertas`, (select `caixa`.`status_caixa` from `caixa` order by `caixa`.`data_hora_abertura` desc limit 1) AS `status_caixa_atual`, (select coalesce(`caixa`.`valor_vendas`,0) from `caixa` where `caixa`.`status_caixa` = 'aberto' order by `caixa`.`data_hora_abertura` desc limit 1) AS `total_caixa_aberto` ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_historico_caixas`
--
DROP TABLE IF EXISTS `vw_historico_caixas`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_historico_caixas`  AS SELECT `c`.`id_caixa` AS `id_caixa`, `c`.`data_hora_abertura` AS `data_hora_abertura`, `c`.`data_hora_fechamento` AS `data_hora_fechamento`, `ua`.`nome_completo` AS `usuario_abertura`, `uf`.`nome_completo` AS `usuario_fechamento`, `c`.`valor_inicial` AS `valor_inicial`, `c`.`valor_vendas` AS `valor_vendas`, `c`.`valor_retiradas` AS `valor_retiradas`, `c`.`valor_suprimentos` AS `valor_suprimentos`, `c`.`valor_esperado` AS `valor_esperado`, `c`.`valor_informado` AS `valor_informado`, `c`.`diferenca` AS `diferenca`, CASE WHEN abs(`c`.`diferenca`) <= 5 THEN 'OK' WHEN abs(`c`.`diferenca`) <= 20 THEN 'Atenção' ELSE 'Crítico' END AS `status_diferenca`, `c`.`status_caixa` AS `status_caixa`, timestampdiff(HOUR,`c`.`data_hora_abertura`,`c`.`data_hora_fechamento`) AS `horas_operacao` FROM ((`caixa` `c` join `usuarios` `ua` on(`c`.`id_usuario_abertura` = `ua`.`id_usuario`)) left join `usuarios` `uf` on(`c`.`id_usuario_fechamento` = `uf`.`id_usuario`)) ORDER BY `c`.`data_hora_abertura` DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_historico_estoque`
--
DROP TABLE IF EXISTS `vw_historico_estoque`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_historico_estoque`  AS SELECT `me`.`id_movimentacao` AS `id_movimentacao`, `p`.`nome_produto` AS `nome_produto`, `u`.`nome_completo` AS `usuario`, `me`.`tipo_movimentacao` AS `tipo_movimentacao`, `me`.`quantidade` AS `quantidade`, `me`.`estoque_anterior` AS `estoque_anterior`, `me`.`estoque_novo` AS `estoque_novo`, `me`.`motivo` AS `motivo`, `me`.`data_hora_movimentacao` AS `data_hora_movimentacao` FROM ((`movimentacoes_estoque` `me` join `produtos` `p` on(`me`.`id_produto` = `p`.`id_produto`)) join `usuarios` `u` on(`me`.`id_usuario` = `u`.`id_usuario`)) ORDER BY `me`.`data_hora_movimentacao` DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_itens_cozinha_pendentes`
--
DROP TABLE IF EXISTS `vw_itens_cozinha_pendentes`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_itens_cozinha_pendentes`  AS SELECT `iv`.`id_item_venda` AS `id_item_venda`, `iv`.`id_venda` AS `id_venda`, `v`.`numero_venda` AS `numero_venda`, `iv`.`id_produto` AS `id_produto`, `iv`.`nome_produto_snapshot` AS `nome_produto_snapshot`, `iv`.`quantidade` AS `quantidade`, `iv`.`observacoes` AS `observacoes_item`, `v`.`observacoes` AS `observacoes_venda`, `iv`.`status_preparo` AS `status_preparo`, `iv`.`id_usuario_cozinha` AS `id_usuario_cozinha`, `u_cozinha`.`nome_completo` AS `cozinheiro_nome`, `iv`.`data_hora_inicio_preparo` AS `data_hora_inicio_preparo`, `iv`.`data_hora_pronto` AS `data_hora_pronto`, `iv`.`data_hora_entregue` AS `data_hora_entregue`, `v`.`data_hora_venda` AS `data_hora_venda`, timestampdiff(MINUTE,`v`.`data_hora_venda`,current_timestamp()) AS `minutos_espera`, `p`.`id_categoria` AS `id_categoria`, `c`.`nome_categoria` AS `nome_categoria` FROM ((((`itens_venda` `iv` join `vendas` `v` on(`iv`.`id_venda` = `v`.`id_venda`)) join `produtos` `p` on(`iv`.`id_produto` = `p`.`id_produto`)) join `categorias` `c` on(`p`.`id_categoria` = `c`.`id_categoria`)) left join `usuarios` `u_cozinha` on(`iv`.`id_usuario_cozinha` = `u_cozinha`.`id_usuario`)) WHERE `v`.`status_venda` = 'aberta' AND `iv`.`status_preparo` in ('pendente','em_preparo','pronto') ORDER BY CASE `iv`.`status_preparo` WHEN 'pendente' THEN 1 WHEN 'em_preparo' THEN 2 WHEN 'pronto' THEN 3 END ASC, `v`.`data_hora_venda` ASC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_itens_pedido_pendentes`
--
DROP TABLE IF EXISTS `vw_itens_pedido_pendentes`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_itens_pedido_pendentes`  AS SELECT `ip`.`id_item_pedido` AS `id_item_pedido`, `ip`.`id_pedido` AS `id_pedido`, `p`.`numero_pedido` AS `numero_pedido`, `ip`.`id_item_venda` AS `id_item_venda`, `ip`.`id_produto` AS `id_produto`, `ip`.`nome_produto_snapshot` AS `nome_produto_snapshot`, `ip`.`quantidade` AS `quantidade`, `ip`.`observacoes_item` AS `observacoes_item`, `p`.`observacoes` AS `observacoes_pedido`, `ip`.`status_preparo` AS `status_preparo`, `ip`.`id_usuario_cozinha` AS `id_usuario_cozinha`, `u_cozinha`.`nome_completo` AS `cozinheiro_nome`, `ip`.`data_hora_inicio_preparo` AS `data_hora_inicio_preparo`, `ip`.`data_hora_pronto` AS `data_hora_pronto`, `ip`.`data_hora_entregue` AS `data_hora_entregue`, `p`.`data_hora_pedido` AS `data_hora_pedido`, timestampdiff(MINUTE,`p`.`data_hora_pedido`,current_timestamp()) AS `minutos_espera`, `p`.`prioridade` AS `prioridade_pedido`, `ip`.`prioridade_item` AS `prioridade_item`, `cat`.`id_categoria` AS `id_categoria`, `cat`.`nome_categoria` AS `nome_categoria` FROM ((((`itens_pedido` `ip` join `pedidos` `p` on(`ip`.`id_pedido` = `p`.`id_pedido`)) join `produtos` `prod` on(`ip`.`id_produto` = `prod`.`id_produto`)) join `categorias` `cat` on(`prod`.`id_categoria` = `cat`.`id_categoria`)) left join `usuarios` `u_cozinha` on(`ip`.`id_usuario_cozinha` = `u_cozinha`.`id_usuario`)) WHERE `p`.`status_pedido` in ('pendente','em_preparo','pronto') AND `ip`.`status_preparo` in ('pendente','em_preparo','pronto') ORDER BY CASE `ip`.`prioridade_item` WHEN 'urgente' THEN 1 WHEN 'alta' THEN 2 WHEN 'normal' THEN 3 END ASC, CASE `ip`.`status_preparo` WHEN 'pendente' THEN 1 WHEN 'em_preparo' THEN 2 WHEN 'pronto' THEN 3 END ASC, `p`.`data_hora_pedido` ASC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_metas_vs_realizado`
--
DROP TABLE IF EXISTS `vw_metas_vs_realizado`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_metas_vs_realizado`  AS SELECT `m`.`mes` AS `mes`, `m`.`ano` AS `ano`, `m`.`meta_faturamento` AS `meta_faturamento`, `m`.`meta_quantidade_vendas` AS `meta_quantidade_vendas`, `m`.`meta_ticket_medio` AS `meta_ticket_medio`, coalesce(sum(`v`.`valor_total`),0) AS `faturamento_realizado`, coalesce(count(`v`.`id_venda`),0) AS `vendas_realizadas`, coalesce(avg(`v`.`valor_total`),0) AS `ticket_medio_realizado`, round(coalesce(sum(`v`.`valor_total`),0) / `m`.`meta_faturamento` * 100,2) AS `percentual_meta_faturamento`, round(coalesce(count(`v`.`id_venda`),0) / `m`.`meta_quantidade_vendas` * 100,2) AS `percentual_meta_vendas` FROM (`metas_vendas` `m` left join `vendas` `v` on(month(`v`.`data_hora_venda`) = `m`.`mes` and year(`v`.`data_hora_venda`) = `m`.`ano` and `v`.`status_venda` = 'finalizada')) GROUP BY `m`.`mes`, `m`.`ano`, `m`.`meta_faturamento`, `m`.`meta_quantidade_vendas`, `m`.`meta_ticket_medio` ORDER BY `m`.`ano` DESC, `m`.`mes` DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_pedidos_cozinha`
--
DROP TABLE IF EXISTS `vw_pedidos_cozinha`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_pedidos_cozinha`  AS SELECT `v`.`id_venda` AS `id_venda`, `v`.`numero_venda` AS `numero_venda`, `v`.`data_hora_venda` AS `data_hora_venda`, `v`.`nome_cliente` AS `nome_cliente`, `v`.`observacoes` AS `observacoes_venda`, count(distinct `iv`.`id_item_venda`) AS `total_itens`, count(distinct case when `iv`.`status_preparo` = 'pendente' then `iv`.`id_item_venda` end) AS `itens_pendentes`, count(distinct case when `iv`.`status_preparo` = 'em_preparo' then `iv`.`id_item_venda` end) AS `itens_em_preparo`, count(distinct case when `iv`.`status_preparo` = 'pronto' then `iv`.`id_item_venda` end) AS `itens_prontos`, count(distinct case when `iv`.`status_preparo` = 'entregue' then `iv`.`id_item_venda` end) AS `itens_entregues`, `u`.`nome_completo` AS `atendente_nome`, timestampdiff(MINUTE,`v`.`data_hora_venda`,current_timestamp()) AS `minutos_espera` FROM ((`vendas` `v` join `usuarios` `u` on(`v`.`id_usuario` = `u`.`id_usuario`)) left join `itens_venda` `iv` on(`v`.`id_venda` = `iv`.`id_venda`)) WHERE `v`.`status_venda` = 'aberta' GROUP BY `v`.`id_venda`, `v`.`numero_venda`, `v`.`data_hora_venda`, `v`.`nome_cliente`, `v`.`observacoes`, `u`.`nome_completo` HAVING `itens_pendentes` > 0 OR `itens_em_preparo` > 0 OR `itens_prontos` > 0 ORDER BY `v`.`data_hora_venda` ASC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_pedidos_cozinha_otimizada`
--
DROP TABLE IF EXISTS `vw_pedidos_cozinha_otimizada`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_pedidos_cozinha_otimizada`  AS SELECT `p`.`id_pedido` AS `id_pedido`, `p`.`numero_pedido` AS `numero_pedido`, `p`.`id_venda` AS `id_venda`, `v`.`numero_venda` AS `numero_venda`, `p`.`data_hora_pedido` AS `data_hora_pedido`, `p`.`nome_cliente` AS `nome_cliente`, `p`.`observacoes` AS `observacoes`, `p`.`status_pedido` AS `status_pedido`, `p`.`prioridade` AS `prioridade`, `p`.`data_hora_inicio_preparo` AS `data_hora_inicio_preparo`, `p`.`data_hora_pronto` AS `data_hora_pronto`, `p`.`tempo_estimado_preparo` AS `tempo_estimado_preparo`, `p`.`tempo_real_preparo` AS `tempo_real_preparo`, timestampdiff(MINUTE,`p`.`data_hora_pedido`,current_timestamp()) AS `minutos_espera`, count(distinct `ip`.`id_item_pedido`) AS `total_itens`, count(distinct case when `ip`.`status_preparo` = 'pendente' then `ip`.`id_item_pedido` end) AS `itens_pendentes`, count(distinct case when `ip`.`status_preparo` = 'em_preparo' then `ip`.`id_item_pedido` end) AS `itens_em_preparo`, count(distinct case when `ip`.`status_preparo` = 'pronto' then `ip`.`id_item_pedido` end) AS `itens_prontos`, count(distinct case when `ip`.`status_preparo` = 'entregue' then `ip`.`id_item_pedido` end) AS `itens_entregues`, `u_atendente`.`nome_completo` AS `atendente_nome`, `u_cozinha`.`nome_completo` AS `cozinheiro_responsavel` FROM ((((`pedidos` `p` join `vendas` `v` on(`p`.`id_venda` = `v`.`id_venda`)) join `usuarios` `u_atendente` on(`p`.`id_usuario_atendente` = `u_atendente`.`id_usuario`)) left join `usuarios` `u_cozinha` on(`p`.`id_usuario_cozinha_responsavel` = `u_cozinha`.`id_usuario`)) left join `itens_pedido` `ip` on(`p`.`id_pedido` = `ip`.`id_pedido`)) WHERE `p`.`status_pedido` in ('pendente','em_preparo','pronto') AND `v`.`status_venda` = 'aberta' GROUP BY `p`.`id_pedido`, `p`.`numero_pedido`, `p`.`id_venda`, `v`.`numero_venda`, `p`.`data_hora_pedido`, `p`.`nome_cliente`, `p`.`observacoes`, `p`.`status_pedido`, `p`.`prioridade`, `p`.`data_hora_inicio_preparo`, `p`.`data_hora_pronto`, `p`.`tempo_estimado_preparo`, `p`.`tempo_real_preparo`, `u_atendente`.`nome_completo`, `u_cozinha`.`nome_completo` HAVING `total_itens` > 0 AND (`itens_pendentes` > 0 OR `itens_em_preparo` > 0) ORDER BY CASE `p`.`prioridade` WHEN 'urgente' THEN 1 WHEN 'alta' THEN 2 WHEN 'normal' THEN 3 END ASC, `p`.`data_hora_pedido` ASC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_performance_vendedores`
--
DROP TABLE IF EXISTS `vw_performance_vendedores`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_performance_vendedores`  AS SELECT `u`.`id_usuario` AS `id_usuario`, `u`.`nome_completo` AS `nome_completo`, `u`.`cargo` AS `cargo`, count(`v`.`id_venda`) AS `total_vendas`, sum(`v`.`valor_total`) AS `faturamento_total`, avg(`v`.`valor_total`) AS `ticket_medio`, max(`v`.`valor_total`) AS `maior_venda`, min(`v`.`data_hora_venda`) AS `primeira_venda`, max(`v`.`data_hora_venda`) AS `ultima_venda` FROM (`usuarios` `u` left join `vendas` `v` on(`u`.`id_usuario` = `v`.`id_usuario` and `v`.`status_venda` = 'finalizada')) WHERE `u`.`ativo` = 1 GROUP BY `u`.`id_usuario`, `u`.`nome_completo`, `u`.`cargo` ORDER BY sum(`v`.`valor_total`) DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_produtos_estoque_baixo`
--
DROP TABLE IF EXISTS `vw_produtos_estoque_baixo`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_produtos_estoque_baixo`  AS SELECT `p`.`id_produto` AS `id_produto`, `p`.`nome_produto` AS `nome_produto`, `c`.`nome_categoria` AS `nome_categoria`, `p`.`estoque_atual` AS `estoque_atual`, `p`.`estoque_minimo` AS `estoque_minimo`, `p`.`estoque_minimo`- `p`.`estoque_atual` AS `quantidade_repor` FROM (`produtos` `p` join `categorias` `c` on(`p`.`id_categoria` = `c`.`id_categoria`)) WHERE `p`.`estoque_atual` <= `p`.`estoque_minimo` AND `p`.`controla_estoque` = 1 AND `p`.`ativo` = 1 ORDER BY `p`.`estoque_minimo`- `p`.`estoque_atual` DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_produtos_mais_vendidos`
--
DROP TABLE IF EXISTS `vw_produtos_mais_vendidos`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_produtos_mais_vendidos`  AS SELECT `p`.`id_produto` AS `id_produto`, `p`.`nome_produto` AS `nome_produto`, `c`.`nome_categoria` AS `nome_categoria`, sum(`iv`.`quantidade`) AS `quantidade_vendida`, sum(`iv`.`subtotal_item`) AS `faturamento_total`, count(distinct `iv`.`id_venda`) AS `numero_vendas` FROM (((`itens_venda` `iv` join `produtos` `p` on(`iv`.`id_produto` = `p`.`id_produto`)) join `categorias` `c` on(`p`.`id_categoria` = `c`.`id_categoria`)) join `vendas` `v` on(`iv`.`id_venda` = `v`.`id_venda`)) WHERE `v`.`status_venda` = 'finalizada' GROUP BY `p`.`id_produto`, `p`.`nome_produto`, `c`.`nome_categoria` ORDER BY sum(`iv`.`quantidade`) DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_produtos_vencimento_proximo`
--
DROP TABLE IF EXISTS `vw_produtos_vencimento_proximo`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_produtos_vencimento_proximo`  AS SELECT `p`.`id_produto` AS `id_produto`, `p`.`nome_produto` AS `nome_produto`, `c`.`nome_categoria` AS `nome_categoria`, `p`.`estoque_atual` AS `estoque_atual`, `me`.`data_validade` AS `data_validade`, to_days(`me`.`data_validade`) - to_days(curdate()) AS `dias_para_vencer` FROM ((`produtos` `p` join `categorias` `c` on(`p`.`id_categoria` = `c`.`id_categoria`)) join `movimentacoes_estoque` `me` on(`p`.`id_produto` = `me`.`id_produto`)) WHERE `p`.`perecivel` = 1 AND `p`.`ativo` = 1 AND `me`.`data_validade` is not null AND `me`.`data_validade` >= curdate() AND to_days(`me`.`data_validade`) - to_days(curdate()) <= 7 GROUP BY `p`.`id_produto`, `p`.`nome_produto`, `c`.`nome_categoria`, `p`.`estoque_atual`, `me`.`data_validade` ORDER BY to_days(`me`.`data_validade`) - to_days(curdate()) ASC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_ranking_categorias`
--
DROP TABLE IF EXISTS `vw_ranking_categorias`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_ranking_categorias`  AS SELECT `c`.`id_categoria` AS `id_categoria`, `c`.`nome_categoria` AS `nome_categoria`, count(distinct `v`.`id_venda`) AS `total_vendas`, sum(`iv`.`quantidade`) AS `quantidade_vendida`, sum(`iv`.`subtotal_item`) AS `faturamento_total`, avg(`iv`.`preco_unitario`) AS `preco_medio` FROM (((`categorias` `c` join `produtos` `p` on(`c`.`id_categoria` = `p`.`id_categoria`)) join `itens_venda` `iv` on(`p`.`id_produto` = `iv`.`id_produto`)) join `vendas` `v` on(`iv`.`id_venda` = `v`.`id_venda`)) WHERE `v`.`status_venda` = 'finalizada' GROUP BY `c`.`id_categoria`, `c`.`nome_categoria` ORDER BY sum(`iv`.`subtotal_item`) DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_resumo_vendas_dia`
--
DROP TABLE IF EXISTS `vw_resumo_vendas_dia`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_resumo_vendas_dia`  AS SELECT cast(`v`.`data_hora_venda` as date) AS `data_venda`, count(`v`.`id_venda`) AS `total_vendas`, sum(`v`.`valor_total`) AS `faturamento_total`, avg(`v`.`valor_total`) AS `ticket_medio`, sum(case when `v`.`forma_pagamento` = 'dinheiro' then `v`.`valor_total` else 0 end) AS `total_dinheiro`, sum(case when `v`.`forma_pagamento` = 'debito' then `v`.`valor_total` else 0 end) AS `total_debito`, sum(case when `v`.`forma_pagamento` = 'credito' then `v`.`valor_total` else 0 end) AS `total_credito`, sum(case when `v`.`forma_pagamento` = 'pix' then `v`.`valor_total` else 0 end) AS `total_pix` FROM `vendas` AS `v` WHERE `v`.`status_venda` = 'finalizada' GROUP BY cast(`v`.`data_hora_venda` as date) ORDER BY cast(`v`.`data_hora_venda` as date) DESC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_vendas_por_dia_semana`
--
DROP TABLE IF EXISTS `vw_vendas_por_dia_semana`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_vendas_por_dia_semana`  AS SELECT dayname(`vendas`.`data_hora_venda`) AS `dia_semana`, dayofweek(`vendas`.`data_hora_venda`) AS `numero_dia`, count(0) AS `total_vendas`, sum(`vendas`.`valor_total`) AS `faturamento`, avg(`vendas`.`valor_total`) AS `ticket_medio` FROM `vendas` WHERE `vendas`.`status_venda` = 'finalizada' AND cast(`vendas`.`data_hora_venda` as date) >= curdate() - interval 90 day GROUP BY dayname(`vendas`.`data_hora_venda`), dayofweek(`vendas`.`data_hora_venda`) ORDER BY dayofweek(`vendas`.`data_hora_venda`) ASC ;

-- --------------------------------------------------------

--
-- Estrutura para view `vw_vendas_por_hora`
--
DROP TABLE IF EXISTS `vw_vendas_por_hora`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `vw_vendas_por_hora`  AS SELECT hour(`vendas`.`data_hora_venda`) AS `hora`, count(0) AS `total_vendas`, sum(`vendas`.`valor_total`) AS `faturamento`, avg(`vendas`.`valor_total`) AS `ticket_medio` FROM `vendas` WHERE `vendas`.`status_venda` = 'finalizada' AND cast(`vendas`.`data_hora_venda` as date) >= curdate() - interval 30 day GROUP BY hour(`vendas`.`data_hora_venda`) ORDER BY hour(`vendas`.`data_hora_venda`) ASC ;

--
-- Índices para tabelas despejadas
--

--
-- Índices de tabela `auditoria`
--
ALTER TABLE `auditoria`
  ADD PRIMARY KEY (`id_auditoria`),
  ADD KEY `idx_usuario` (`id_usuario`),
  ADD KEY `idx_tabela` (`tabela_afetada`),
  ADD KEY `idx_acao` (`acao`),
  ADD KEY `idx_data_hora` (`data_hora_acao`),
  ADD KEY `idx_auditoria_periodo` (`data_hora_acao`,`tabela_afetada`);

--
-- Índices de tabela `caixa`
--
ALTER TABLE `caixa`
  ADD PRIMARY KEY (`id_caixa`),
  ADD KEY `id_usuario_fechamento` (`id_usuario_fechamento`),
  ADD KEY `idx_usuario_abertura` (`id_usuario_abertura`),
  ADD KEY `idx_data_abertura` (`data_hora_abertura`),
  ADD KEY `idx_status` (`status_caixa`);

--
-- Índices de tabela `categorias`
--
ALTER TABLE `categorias`
  ADD PRIMARY KEY (`id_categoria`),
  ADD UNIQUE KEY `nome_categoria` (`nome_categoria`),
  ADD KEY `idx_nome` (`nome_categoria`),
  ADD KEY `idx_ativo` (`ativo`);

--
-- Índices de tabela `compras`
--
ALTER TABLE `compras`
  ADD PRIMARY KEY (`id_compra`),
  ADD KEY `id_usuario` (`id_usuario`),
  ADD KEY `idx_fornecedor` (`id_fornecedor`),
  ADD KEY `idx_data_compra` (`data_compra`),
  ADD KEY `idx_status` (`status_compra`);

--
-- Índices de tabela `configuracoes`
--
ALTER TABLE `configuracoes`
  ADD PRIMARY KEY (`id_config`),
  ADD UNIQUE KEY `chave_config` (`chave_config`),
  ADD KEY `idx_chave` (`chave_config`);

--
-- Índices de tabela `fornecedores`
--
ALTER TABLE `fornecedores`
  ADD PRIMARY KEY (`id_fornecedor`),
  ADD UNIQUE KEY `cnpj` (`cnpj`),
  ADD KEY `idx_nome` (`nome_fornecedor`),
  ADD KEY `idx_cnpj` (`cnpj`),
  ADD KEY `idx_ativo` (`ativo`);

--
-- Índices de tabela `itens_compra`
--
ALTER TABLE `itens_compra`
  ADD PRIMARY KEY (`id_item_compra`),
  ADD KEY `idx_compra` (`id_compra`),
  ADD KEY `idx_produto` (`id_produto`);

--
-- Índices de tabela `itens_pedido`
--
ALTER TABLE `itens_pedido`
  ADD PRIMARY KEY (`id_item_pedido`),
  ADD KEY `idx_id_pedido` (`id_pedido`),
  ADD KEY `idx_id_item_venda` (`id_item_venda`),
  ADD KEY `idx_id_produto` (`id_produto`),
  ADD KEY `idx_status_preparo` (`status_preparo`),
  ADD KEY `idx_usuario_cozinha` (`id_usuario_cozinha`),
  ADD KEY `idx_pedido_status` (`id_pedido`,`status_preparo`);

--
-- Índices de tabela `itens_venda`
--
ALTER TABLE `itens_venda`
  ADD PRIMARY KEY (`id_item_venda`),
  ADD KEY `idx_venda` (`id_venda`),
  ADD KEY `idx_produto` (`id_produto`),
  ADD KEY `idx_status_preparo` (`status_preparo`),
  ADD KEY `idx_venda_status_preparo` (`id_venda`,`status_preparo`),
  ADD KEY `idx_usuario_cozinha` (`id_usuario_cozinha`);

--
-- Índices de tabela `metas_vendas`
--
ALTER TABLE `metas_vendas`
  ADD PRIMARY KEY (`id_meta`),
  ADD UNIQUE KEY `uk_mes_ano` (`mes`,`ano`),
  ADD KEY `idx_mes_ano` (`mes`,`ano`);

--
-- Índices de tabela `movimentacoes_caixa`
--
ALTER TABLE `movimentacoes_caixa`
  ADD PRIMARY KEY (`id_movimentacao_caixa`),
  ADD KEY `id_usuario` (`id_usuario`),
  ADD KEY `idx_caixa` (`id_caixa`),
  ADD KEY `idx_tipo` (`tipo_movimentacao`),
  ADD KEY `idx_data_hora` (`data_hora_movimentacao`);

--
-- Índices de tabela `movimentacoes_estoque`
--
ALTER TABLE `movimentacoes_estoque`
  ADD PRIMARY KEY (`id_movimentacao`),
  ADD KEY `idx_produto` (`id_produto`),
  ADD KEY `idx_usuario` (`id_usuario`),
  ADD KEY `idx_tipo` (`tipo_movimentacao`),
  ADD KEY `idx_data_hora` (`data_hora_movimentacao`),
  ADD KEY `idx_venda` (`id_venda`);

--
-- Índices de tabela `pedidos`
--
ALTER TABLE `pedidos`
  ADD PRIMARY KEY (`id_pedido`),
  ADD UNIQUE KEY `uk_numero_pedido` (`numero_pedido`),
  ADD KEY `idx_id_venda` (`id_venda`),
  ADD KEY `idx_status_pedido` (`status_pedido`),
  ADD KEY `idx_data_hora_pedido` (`data_hora_pedido`),
  ADD KEY `idx_usuario_atendente` (`id_usuario_atendente`),
  ADD KEY `idx_usuario_cozinha` (`id_usuario_cozinha_responsavel`),
  ADD KEY `idx_pedido_status_data` (`status_pedido`,`data_hora_pedido`);

--
-- Índices de tabela `produtos`
--
ALTER TABLE `produtos`
  ADD PRIMARY KEY (`id_produto`),
  ADD UNIQUE KEY `codigo_barras` (`codigo_barras`),
  ADD KEY `idx_categoria` (`id_categoria`),
  ADD KEY `idx_nome` (`nome_produto`),
  ADD KEY `idx_codigo_barras` (`codigo_barras`),
  ADD KEY `idx_ativo` (`ativo`),
  ADD KEY `idx_destaque` (`destaque`),
  ADD KEY `idx_estoque_baixo` (`estoque_atual`,`estoque_minimo`),
  ADD KEY `idx_produtos_categoria_ativo` (`id_categoria`,`ativo`,`estoque_atual`);

--
-- Índices de tabela `usuarios`
--
ALTER TABLE `usuarios`
  ADD PRIMARY KEY (`id_usuario`),
  ADD UNIQUE KEY `email` (`email`),
  ADD KEY `idx_email` (`email`),
  ADD KEY `idx_ativo` (`ativo`);

--
-- Índices de tabela `vendas`
--
ALTER TABLE `vendas`
  ADD PRIMARY KEY (`id_venda`),
  ADD UNIQUE KEY `numero_venda` (`numero_venda`),
  ADD KEY `idx_numero_venda` (`numero_venda`),
  ADD KEY `idx_usuario` (`id_usuario`),
  ADD KEY `idx_data_hora` (`data_hora_venda`),
  ADD KEY `idx_status` (`status_venda`),
  ADD KEY `idx_forma_pagamento` (`forma_pagamento`),
  ADD KEY `idx_vendas_periodo_usuario` (`data_hora_venda`,`id_usuario`,`status_venda`);

--
-- AUTO_INCREMENT para tabelas despejadas
--

--
-- AUTO_INCREMENT de tabela `auditoria`
--
ALTER TABLE `auditoria`
  MODIFY `id_auditoria` bigint(20) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `caixa`
--
ALTER TABLE `caixa`
  MODIFY `id_caixa` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `categorias`
--
ALTER TABLE `categorias`
  MODIFY `id_categoria` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `compras`
--
ALTER TABLE `compras`
  MODIFY `id_compra` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `configuracoes`
--
ALTER TABLE `configuracoes`
  MODIFY `id_config` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `fornecedores`
--
ALTER TABLE `fornecedores`
  MODIFY `id_fornecedor` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `itens_compra`
--
ALTER TABLE `itens_compra`
  MODIFY `id_item_compra` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `itens_pedido`
--
ALTER TABLE `itens_pedido`
  MODIFY `id_item_pedido` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `itens_venda`
--
ALTER TABLE `itens_venda`
  MODIFY `id_item_venda` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `metas_vendas`
--
ALTER TABLE `metas_vendas`
  MODIFY `id_meta` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `movimentacoes_caixa`
--
ALTER TABLE `movimentacoes_caixa`
  MODIFY `id_movimentacao_caixa` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `movimentacoes_estoque`
--
ALTER TABLE `movimentacoes_estoque`
  MODIFY `id_movimentacao` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `pedidos`
--
ALTER TABLE `pedidos`
  MODIFY `id_pedido` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `produtos`
--
ALTER TABLE `produtos`
  MODIFY `id_produto` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `usuarios`
--
ALTER TABLE `usuarios`
  MODIFY `id_usuario` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `vendas`
--
ALTER TABLE `vendas`
  MODIFY `id_venda` int(11) NOT NULL AUTO_INCREMENT;

--
-- Restrições para tabelas despejadas
--

--
-- Restrições para tabelas `auditoria`
--
ALTER TABLE `auditoria`
  ADD CONSTRAINT `auditoria_ibfk_1` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`) ON DELETE SET NULL;

--
-- Restrições para tabelas `caixa`
--
ALTER TABLE `caixa`
  ADD CONSTRAINT `caixa_ibfk_1` FOREIGN KEY (`id_usuario_abertura`) REFERENCES `usuarios` (`id_usuario`),
  ADD CONSTRAINT `caixa_ibfk_2` FOREIGN KEY (`id_usuario_fechamento`) REFERENCES `usuarios` (`id_usuario`);

--
-- Restrições para tabelas `compras`
--
ALTER TABLE `compras`
  ADD CONSTRAINT `compras_ibfk_1` FOREIGN KEY (`id_fornecedor`) REFERENCES `fornecedores` (`id_fornecedor`),
  ADD CONSTRAINT `compras_ibfk_2` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`);

--
-- Restrições para tabelas `itens_compra`
--
ALTER TABLE `itens_compra`
  ADD CONSTRAINT `itens_compra_ibfk_1` FOREIGN KEY (`id_compra`) REFERENCES `compras` (`id_compra`) ON DELETE CASCADE,
  ADD CONSTRAINT `itens_compra_ibfk_2` FOREIGN KEY (`id_produto`) REFERENCES `produtos` (`id_produto`);

--
-- Restrições para tabelas `itens_pedido`
--
ALTER TABLE `itens_pedido`
  ADD CONSTRAINT `fk_itens_pedido_cozinha` FOREIGN KEY (`id_usuario_cozinha`) REFERENCES `usuarios` (`id_usuario`) ON DELETE SET NULL,
  ADD CONSTRAINT `fk_itens_pedido_item_venda` FOREIGN KEY (`id_item_venda`) REFERENCES `itens_venda` (`id_item_venda`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_itens_pedido_pedido` FOREIGN KEY (`id_pedido`) REFERENCES `pedidos` (`id_pedido`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_itens_pedido_produto` FOREIGN KEY (`id_produto`) REFERENCES `produtos` (`id_produto`);

--
-- Restrições para tabelas `itens_venda`
--
ALTER TABLE `itens_venda`
  ADD CONSTRAINT `fk_itens_venda_usuario_cozinha` FOREIGN KEY (`id_usuario_cozinha`) REFERENCES `usuarios` (`id_usuario`) ON DELETE SET NULL,
  ADD CONSTRAINT `itens_venda_ibfk_1` FOREIGN KEY (`id_venda`) REFERENCES `vendas` (`id_venda`) ON DELETE CASCADE,
  ADD CONSTRAINT `itens_venda_ibfk_2` FOREIGN KEY (`id_produto`) REFERENCES `produtos` (`id_produto`);

--
-- Restrições para tabelas `movimentacoes_caixa`
--
ALTER TABLE `movimentacoes_caixa`
  ADD CONSTRAINT `movimentacoes_caixa_ibfk_1` FOREIGN KEY (`id_caixa`) REFERENCES `caixa` (`id_caixa`),
  ADD CONSTRAINT `movimentacoes_caixa_ibfk_2` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`);

--
-- Restrições para tabelas `movimentacoes_estoque`
--
ALTER TABLE `movimentacoes_estoque`
  ADD CONSTRAINT `movimentacoes_estoque_ibfk_1` FOREIGN KEY (`id_produto`) REFERENCES `produtos` (`id_produto`),
  ADD CONSTRAINT `movimentacoes_estoque_ibfk_2` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`),
  ADD CONSTRAINT `movimentacoes_estoque_ibfk_3` FOREIGN KEY (`id_venda`) REFERENCES `vendas` (`id_venda`) ON DELETE SET NULL;

--
-- Restrições para tabelas `pedidos`
--
ALTER TABLE `pedidos`
  ADD CONSTRAINT `fk_pedidos_atendente` FOREIGN KEY (`id_usuario_atendente`) REFERENCES `usuarios` (`id_usuario`),
  ADD CONSTRAINT `fk_pedidos_cozinha` FOREIGN KEY (`id_usuario_cozinha_responsavel`) REFERENCES `usuarios` (`id_usuario`) ON DELETE SET NULL,
  ADD CONSTRAINT `fk_pedidos_venda` FOREIGN KEY (`id_venda`) REFERENCES `vendas` (`id_venda`) ON DELETE CASCADE;

--
-- Restrições para tabelas `produtos`
--
ALTER TABLE `produtos`
  ADD CONSTRAINT `produtos_ibfk_1` FOREIGN KEY (`id_categoria`) REFERENCES `categorias` (`id_categoria`);

--
-- Restrições para tabelas `vendas`
--
ALTER TABLE `vendas`
  ADD CONSTRAINT `vendas_ibfk_1` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
