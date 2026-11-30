"""Model variants around upstream's HGT classifiers (upstream code stays unmodified).

Contract-level pooling (config.CONTRACT_POOLINGS):

* authors        - upstream HGTVulGraphClassifier as released. Its forward() averages each
                   contract's node embeddings and passes them through `.tolist()` and
                   `torch.tensor(...)`, which cuts the autograd graph: only the final
                   linear layer (`classify`, 258 of 3,465,222 parameters) is trained, the
                   HGT layers stay at their random initialisation.
* differentiable - the same forward() with the averaged embeddings kept as tensors
                   (`torch.stack`), so the loss trains the HGT layers as well. Everything
                   else (features, layers, initialisation, protocol) is unchanged.
"""
from mandohgt import config


def mean_pool(hiddens, node_lists):
    """Mean of each contract's node embeddings, kept on the autograd graph."""
    import torch
    return torch.stack([hiddens[nodes].mean(0) for nodes in node_lists])


def graph_classifier(pooling):
    """The contract-level classifier class for a pooling variant (import inside the
    upstream working directory: sco_models is upstream's package)."""
    if pooling not in config.CONTRACT_POOLINGS:
        raise ValueError(f"unknown pooling {pooling!r} (one of {config.CONTRACT_POOLINGS})")
    from sco_models.model_hgt import HGTVulGraphClassifier
    if pooling == "authors":
        return HGTVulGraphClassifier

    import torch
    import torch.nn.functional as F

    class DifferentiablePoolingGraphClassifier(HGTVulGraphClassifier):
        """upstream HGTVulGraphClassifier.forward with mean_pool instead of .tolist()."""

        def forward(self, batched_g_name, save_featrues=None):
            graph = self.symmetrical_global_graph
            h = {}
            hiddens = torch.zeros((graph.number_of_nodes(), self.hidden_size), device=self.device)
            for ntype in graph.ntypes:
                n_id = self.ntypes_dict[ntype]
                h[ntype] = F.gelu(self.adapt_ws[n_id](graph.nodes[ntype].data['inp']))
            for i in range(self.num_layers):
                h = self.gcs[i](graph, h)
            for ntype, feature in h.items():
                assert len(self.node_ids_dict[ntype]) == feature.shape[0]
                hiddens[self.node_ids_dict[ntype]] = feature
            batched_graph_embedded = mean_pool(
                hiddens, [self.node_ids_by_filename[g_name] for g_name in batched_g_name]
            ).to(self.device)
            if save_featrues:
                torch.save(batched_graph_embedded, save_featrues)
            output = self.classify(batched_graph_embedded)
            return output, batched_graph_embedded

    return DifferentiablePoolingGraphClassifier
