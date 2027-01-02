# Games Module — Public Interface (`WSP 11`)

## `GameManager` (`modules.gamification.games.src.game_manager`)

- `get_game_manager() -> GameManager`
- `gm.join_game(game_type, username, user_id, *, vs_ai=False, force_new=False) -> dict`
  - `game_type in {"chess", "checkers", "connect4", "ttt", "othello", "nim"}`
- `gm.join_chess(username, user_id, *, vs_ai=False, force_new=False) -> dict`
- `gm.join_checkers(username, user_id, *, vs_ai=False, force_new=False) -> dict`
- `gm.make_move(username, user_id, move, *, game_type=None) -> dict`
  - Routes by active `user_id` membership so concurrent games across different types never collide, and chains instant `0102` Blood WASM AI replies when `vs_ai=True`.
- `gm.play_rps(username, user_id, choice) -> dict`
- `gm.resign(username, user_id, *, game_type=None) -> dict`
- `gm.get_board(username, game_type=None) -> dict`

## `route_livechat_game_command(text, username, user_id) -> Optional[str]`
- Canonical LiveChat slash/bang command router (`src/livechat_game_router.py`).
