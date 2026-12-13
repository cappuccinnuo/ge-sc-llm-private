# MANDO-LLM. Method and reproduction notes

## 1. Research objective and central idea

MANDO-LLM combines a heterogeneous program graph, a heterogeneous graph transformer (HGT) and node features derived from an LLM tokenizer to detect vulnerabilities in smart contracts at two resolutions.

- **Coarse-grained contract detection** determines whether a contract exhibits a given vulnerability category.
- **Fine-grained line localization** identifies the corresponding statements or lines within a contract flagged as potentially vulnerable.

The method extracts structural and lexical information separately and combines them in the HGT. It does not require a full LLM forward pass over the Solidity source. A conventional GNN operating on the CFG alone would omit the distinct call relations and token features used here.

```mermaid
flowchart TD
    A["Solidity source"] --> B["Tree-sitter AST"]
    B --> C["Control-flow graph"]
    B --> D["Call graph"]
    C --> E["Heterogeneous contract graph"]
    D --> E
    E --> F["Canonical relations"]
    E --> G["Node code snippets"]
    G --> H["LLM tokenizer"]
    H --> I["Node features"]
    F --> J["MANDO-LLM HGT"]
    I --> J
    J --> K["Node embeddings"]
    K --> L["Contract classification"]
    K --> M["Node classification and line localization"]
```

Tree-sitter reduces dependence on a configured Solidity compilation environment and a particular compiler version. The system fuses heterogeneous control-flow and call graphs, extracts source-type, relation-type and target-type triples dynamically, and tokenizes the snippet associated with each node. The HGT learns from node types, edge types and code features. Both detection tasks use this representation scheme.

## 2. Five core components

The method comprises the HCG Generator, Meta Relations Extractor, Node Features Extractor, MANDO-LLM GNN and Two-Phase Vulnerability Detector. The sections below follow implementation order.

## 3. HCG Generator

### 3.1 Input

The generator accepts one or more Solidity source files for Ethereum smart contracts. Tree-sitter, which supports incremental parsing, constructs an abstract syntax tree (AST). This front end reduces problems caused by incompatible compiler versions, missing project dependencies and compilation environment setup.

### 3.2 From the AST to a heterogeneous CFG

For each function, the generator extracts predefined statement types as nodes and inserts directed control-flow edges. In the heterogeneous CFG (HCFG), $G=(V,E,\tau,\phi)$, $V$ and $E$ are the node and edge sets. The maps $\tau(v)$ and $\phi(e)$ assign node and edge types. Statements retain their distinct types.

Consider the following simplified source example.

```solidity
function withdraw(uint amount) public {
    if (balances[msg.sender] >= amount) {
        msg.sender.call{value: amount}("");
        balances[msg.sender] -= amount;
    }
}
```

The function definition leads to an `IfStatement`. On its true branch, an `ExternalCall` precedes an `Assignment`. The false branch bypasses these statements. Each local graph retains statement structure, node types, sequential flow and branch distinctions.

### 3.3 From the AST to a heterogeneous call graph

A function-local CFG cannot capture the complete call structure. The call graph (CG) connects each caller to its callee. Internal calls connect functions of the same contract. External calls cross contract boundaries. Different node types distinguish contracts, functions defined within a contract, external functions and fallback functions. The paper highlights fallback nodes because of their relevance to Ethereum vulnerabilities, particularly reentrancy.

For example, a contract might contain `withdraw()` and `fallback()`. The former can call `check()` internally and invoke an external function through a separate relation.

## 4. Heterogeneous fusion of CFGs and the CG

### 4.1 Motivation

Vulnerability patterns often involve both intraprocedural control flow and interprocedural calls. For example, reasoning about reentrancy can require knowing that `withdraw()` makes an external call and that a state update follows the call. Either graph alone omits part of this context.

### 4.2 Fusion

Heterogeneous graph fusion aligns function nodes in the CFGs and CG that denote the same function. For example, the CG edge from `withdraw()` to `transfer()` links two functions. Each function node also anchors its own sequence of CFG statements.

The resulting heterogeneous contract graph (HCG) combines the HCFGs, the heterogeneous CG and function-node alignment. It represents intraprocedural control flow, calls between functions, external calls between contracts, program entity types and edge types. The paper uses the fused graph as the default experimental representation.

## 5. Dynamic extraction of meta-relations

### 5.1 Definition

For a directed edge $e$ from $s$ to $t$, a meta-relation is the ordered triple $\langle \tau(s),\phi(e),\tau(t)\rangle$. Example triples include

```text
<IfStatement, TRUE, Expression>
<Expression, NEXT, Expression>
<FunctionDefinition, InternalCall, FunctionDefinition>
<FunctionDefinition, ExternalCall, ExternalFunction>
```

Edges of the same type can therefore belong to different canonical relations when either endpoint type differs.

### 5.2 Dynamic construction

Many heterogeneous graph methods require manually specified meta-paths. MANDO-LLM extracts the relations actually observed in the current contract graph without enumerating all possible paths. The paper gives upper bounds of 18 node types and five edge types, yielding at most $18 \times 5 \times 18 = 1620$ triples. Individual graphs typically contain only tens to hundreds of distinct triples. The training pipeline extracts these relations dynamically and supplies them to the HGT layers.

### 5.3 Reflective relations

A connection from A to B under relation $r$ can be accompanied by a reverse connection from B to A, denoted here by $r'$. The reverse connection extends message passing without redefining program execution. The paper describes HCGs as largely tree-like, with relatively few back edges associated with loops. Reverse connections broaden the available context for nodes with a single incoming neighbor.

## 6. Node features from LLM tokenizers

### 6.1 Why code features matter

Node types, edge types and meta-relations describe structure but may leave the semantics of the corresponding source ambiguous. For example, `balances[msg.sender] = 0;` and `msg.sender.call{value: amount}("");` may both be classified as `expression_statement` while performing very different operations. The source snippet supplies additional information.

### 6.2 Tokenization without a full encoder

The method maps each node snippet through a pretrained LLM tokenizer to obtain token-based node attributes. This uses the learned vocabulary and tokenization procedure while avoiding the memory and computation of full encoder inference and the cost of fine-tuning for new languages or tasks.

### 6.3 Three tokenizers

Solidity-T5 specializes in Solidity through domain-specific training and uses SentencePiece BPE. StarCoder uses BPE and was pretrained on more than 80 programming languages. CodeT5p-770m belongs to the CodeT5 family and learns code-specific BPE units from large code corpora. Appendix B records the vocabulary sizes and the discrepancy in the reported StarCoder size.

## 7. MANDO-LLM GNN and heterogeneous message passing

### 7.1 Inputs

The HGT jointly consumes HCG topology, node and edge types, meta-relations and node features. This brings structural context and code information into the same computation.

### 7.2 Core operation

For target $t$ and neighbors $s_1,s_2,\ldots$, the model accounts for source and target types, relation type and current node representations. The target supplies the query and its neighbors supply keys. Attention is relation-dependent. After multiple layers, the resulting embeddings encode each node’s code features, neighborhood, control flow, call context and node and relation types.

## 8. Three components of an HGT layer

### 8.1 Heterogeneous mutual attention

The model computes relation-dependent attention between the target query and source keys. A CFG edge between expressions and a call edge between functions may use different attention parameters even with equal neighborhood sizes.

### 8.2 Heterogeneous message passing

Each source embedding undergoes a node-type-specific transformation followed by a relation-specific transformation to produce a message. This permits message distributions to vary across node and relation types.

### 8.3 Target-specific heterogeneous message aggregation

Each target combines neighbor messages with their attention weights. The paper describes an MLP with ELU activation for target-specific aggregation. The contextual representation at layer $l$ is $h_t^{(l)}$. After $L$ layers, $h_t^{(L)}$ is the final node embedding.

## 9. Interpretation of node embeddings

Consider four graph nodes $N_1,N_2,N_3,N_4$ with inputs $x_1,x_2,x_3,x_4$. The HGT maps each $x_i$ in its graph context to $h_i$. Each embedding incorporates local code, neighboring nodes, control flow, calls, node types and relation types. These embeddings support both contract detection and localization.

## 10. Two-phase vulnerability detection

### 10.1 Contract-level classification

For a given vulnerability category, the HGT processes the contract HCG. An MLP classifies the learned graph representation as clean or vulnerable. A confidence score strictly greater than 0.5 marks a contract as potentially vulnerable. This stage filters the contracts passed to localization.

### 10.2 Line-level localization

For a contract flagged by the first stage, a node classifier consumes the HGT embeddings. For example, it may assign negative labels to $h_1,h_2,h_4$ and a positive label to $h_3$. A score strictly greater than 0.5 for the target category identifies a vulnerable node. The source mapping associates that node with a source file and statement or line. The two tasks share the HGT representation framework.

## 11. Classifiers and training objective

Both tasks use MLP classifiers with softmax output and cross-entropy loss. Training uses backpropagation and gradient-based optimization. The paper’s main text does not name the optimizer, so it cannot alone establish the use of Adam or AdamW.

## 12. Reproduction from source

The following sequence reconstructs the workflow from Solidity files without relying on a pretrained `.pth` checkpoint.

1. Prepare vulnerable and clean contracts and contract- and line-level labels.
2. Parse the source with Tree-sitter.
3. Obtain the AST.
4. Build an HCFG for each function.
5. Build the heterogeneous CG from the AST.
6. Fuse the graphs into the HCG.
7. Extract canonical meta-relations.
8. Extract node features with Solidity-T5, StarCoder or CodeT5p-770m tokenization.
9. Assemble the HGT input from relations and features.
10. Apply two HGT layers to obtain contextual node embeddings.
11. Classify graphs as clean or vulnerable.
12. Classify nodes and map positive predictions to source lines.

## 13. Dataset construction

- **SmartBugs Curated** contains 143 annotated contracts and 208 tagged vulnerabilities in nine original categories.
- **SolidiFI-Benchmark** contains 350 distinct contracts with 9,369 injected vulnerabilities across seven categories.
- **DAppSCAN** contains 39,904 Solidity files from 682 real-world DApp projects and 1,618 SWC weaknesses. Mapping to the seven categories used in the paper yields 614 vulnerable Solidity files.
- **SmartBugs Wild** originally contains 47,398 contracts. The authors screened the corpus with 11 tools integrated into SmartBugs and selected 2,742 contracts for the clean pool.

## 14. Target categories

The seven tasks address access control, arithmetic, denial of service, front running, reentrancy, time manipulation and unchecked low-level calls. The classifier is retrained for each category without requiring a handcrafted graph pattern for each vulnerability.

## 15. Datasets A and B

Dataset A combines vulnerable examples from SmartBugs Curated and SolidiFI-Benchmark. Dataset B combines vulnerable examples from DAppSCAN and SolidiFI-Benchmark. Both include randomly selected contracts from the screened SmartBugs Wild pool.

## 16. Sample construction by task

The contract-level task uses a 1:1 clean-to-vulnerable ratio to balance graph classification. The localization task uses vulnerable contracts only because its objective is to locate vulnerable nodes within those contracts. The paper reports positive-node proportions of approximately 33.14% for Dataset A and 26.07% for Dataset B. Node-level class imbalance therefore remains substantial.

## 17. Evaluation metrics

Precision is $TP/(TP+FP)$, recall is $TP/(TP+FN)$ and $F_1=2PR/(P+R)$ for precision $P$ and recall $R$. Buggy-F1 measures F1 for the vulnerable class. Macro-F1 averages the class-specific F1 scores. The paper also discusses EXAM, Top-N Accuracy, Mean Average Rank, Mean First Rank and RImp for fault localization, but the principal reported metrics are F1 scores.

## 18. Baselines

| Family | Methods |
|---|---|
| Conventional graph representation learning | GAE, LINE, node2vec |
| Recurrent networks | Vanilla-RNN, LSTM, GRU |
| LLM encoder-only | Solidity-T5, StarCoder, CodeT5p-770m |
| Previous framework | MANDO-HGT |
| Additional line-level tools | Manticore, Mythril, Oyente, Securify, Slither, SmartCheck |
| Additional prompting baselines on Dataset B | DeepSeek, GPT-4.0, Gemini Pro |

The encoder-only baselines obtain code representations from a pretrained encoder and adapt the final hidden representation to a classifier. MANDO-LLM uses tokenization for the node inputs.

## Appendix A. Reported experimental settings

| Setting | Contract level | Line level | Interpretation |
|---|---|---|---|
| Node feature dimension | 512 | 512 | Common input size |
| HGT hidden dimension | 128 | 128 | Reduced from 256 in the HGT reimplementation |
| HGT layers | 2 | 2 | Two layers |
| Attention heads | 8 | 8 | Multihead attention |
| Learning rate | 0.0005 → 0.01 | 0.0002 → 0.005 | Adaptive |
| Cross-validation | 5-fold | 10-fold | Average across folds |
| Early-stopping patience | 7 | 7 | Consecutive checks |
| Early-stopping delta | 0.001 | 0.001 | Loss improvement threshold |
| Loss | Cross-entropy | Cross-entropy | Graph and node classification |
| Prediction head | MLP | MLP | Softmax output |
| Confidence threshold | 0.5 | 0.5 | Strictly greater than 0.5 for the positive class |
| Feature extractor | LLM tokenizer | LLM tokenizer | Full encoder omitted |
| Clean to vulnerable | 1:1 | Vulnerable contracts only | Task-specific sampling |
| Hardware | 2 × A100-PCIE-80GB | 2 × A100-PCIE-80GB | Experimental server |
| CUDA | 11.2 | 11.2 | Runtime |

## Appendix B. Tokenizer settings

| Tokenizer | Type | Vocabulary size | Training domain |
|---|---|---:|---|
| Solidity-T5 | SentencePiece BPE | 32,100 | Solidity |
| StarCoder | BPE | 49,152 | More than 80 programming languages |
| CodeT5p-770m | Code-specific BPE | 32,100 | Large code corpora |

The results discussion gives 49,153 for StarCoder, one more than the 49,152 stated in the methods section. Load the specified tokenizer directly for reproduction. Avoid hardcoding its vocabulary size.

## Appendix C. Dataset A

| Vulnerability | Total / Buggy Contracts | Nodes | Edges | Buggy Nodes |
|---|---:|---:|---:|---:|
| Access Control | 114 / 57 | 13,432 | 15,538 | 2,977 |
| Arithmetic | 120 / 60 | 16,157 | 17,591 | 5,395 |
| Denial of Service | 92 / 46 | 12,909 | 14,366 | 4,106 |
| Front Running | 88 / 44 | 19,415 | 22,278 | 10,400 |
| Reentrancy | 142 / 71 | 18,312 | 19,267 | 6,570 |
| Time Manipulation | 100 / 50 | 15,699 | 18,564 | 5,800 |
| Unchecked Low-Level Calls | 190 / 95 | 17,525 | 20,952 | 2,352 |
| Total | 846 / 423 | 113,449 | 128,556 | 37,600 |

## Appendix D. Dataset B

| Vulnerability | Total / Buggy Contracts | Nodes | Edges | Buggy Nodes |
|---|---:|---:|---:|---:|
| Access Control | 244 / 122 | 22,214 | 27,019 | 5,794 |
| Arithmetic | 372 / 186 | 51,138 | 64,166 | 10,306 |
| Denial of Service | 316 / 158 | 38,631 | 48,891 | 7,280 |
| Front Running | 252 / 126 | 33,007 | 39,629 | 14,486 |
| Reentrancy | 326 / 163 | 36,579 | 42,519 | 10,429 |
| Time Manipulation | 172 / 86 | 21,431 | 25,818 | 7,067 |
| Unchecked Low-Level Calls | 246 / 123 | 23,940 | 29,846 | 3,821 |
| Total | 1,928 / 964 | 226,940 | 277,888 | 59,183 |

## Appendix E. Unreported training parameters

The paper’s Parameter Settings section does not specify the following details.

- Batch size and total number of epochs
- Optimizer identity (Adam, AdamW or SGD)
- Weight decay, dropout and random seed
- Learning-rate scheduler implementation and internal OneCycleLR parameters
- Gradient clipping and batch normalization

Keep separate records for **Paper Settings**, **Implementation Settings** and **Local Reproduction Settings**. Defaults in a later GitHub revision cannot establish the configuration of the original experiments.

## Appendix F. Reproduction checklist

- [ ] Confirm that the Solidity files match Dataset A or Dataset B.
- [ ] Check the clean and vulnerable contract counts against the paper.
- [ ] Verify that Tree-sitter produces an AST.
- [ ] Construct an HCFG for each function.
- [ ] Check that the CG represents calls between functions.
- [ ] Verify heterogeneous CFG and CG fusion.
- [ ] Preserve node and edge types.
- [ ] Extract meta-relations dynamically.
- [ ] Include reflective relations.
- [ ] Associate each node with a source snippet.
- [ ] Verify tokenizer loading.
- [ ] Check the 512-dimensional input.
- [ ] Check the HGT hidden dimension of 128.
- [ ] Use two HGT layers.
- [ ] Use eight attention heads.
- [ ] Use five folds for contract classification.
- [ ] Use ten folds for line-level localization.
- [ ] Set early-stopping patience to seven.
- [ ] Set early-stopping delta to 0.001.
- [ ] Maintain the 1:1 contract-level ratio.
- [ ] Restrict the localization task to vulnerable contracts.
- [ ] Average final results over all folds.
- [ ] Report Buggy-F1 and Macro-F1.

## Summary

MANDO-LLM uses Tree-sitter to construct a heterogeneous graph of Solidity control flow and calls, extracts canonical relations dynamically, tokenizes each node’s code and applies relation-aware HGT message passing to support contract classification and line-level localization.
