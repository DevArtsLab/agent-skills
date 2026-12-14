# Code Patterns

- Paginate every GraphQL/list connection with pageInfo cursors; a truncated first page silently drops newer items behind resolved history. (tool-review-watch#1)
- Mark handled only the IDs actually dispatched; a "largest id" dedupe marker marks unsent work as done. (tool-review-watch#1)
