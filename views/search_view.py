import flet as ft
from typing import Callable, List, Dict, Any


class SearchView:
    def __init__(self, search_fn: Callable[[str], List[Dict[str, Any]]], on_view_details: Callable[[Dict[str, Any]], None]):
        self.search_fn = search_fn
        self.on_view_details = on_view_details

        self.current_results = self.search_fn("")

        self.query_field = ft.TextField(
            hint_text="Введите описание инцидента или запрос (например: 'блокировка транзакции' или 'ВЫБРАТЬ')...",
            expand=True,
            prefix_icon=ft.Icons.SEARCH,
            on_submit=self._on_search_clicked,
        )
        self.search_button = ft.FilledButton(
            content="Найти",
            icon=ft.Icons.SEARCH,
            on_click=self._on_search_clicked,
        )

        self.results_column = ft.Column(spacing=10, scroll=ft.ScrollMode.ADAPTIVE)
        self._render_results()

    def build_ui(self) -> ft.Control:
        search_card = ft.Card(
            content=ft.Container(
                padding=16,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.SEARCH_ROUNDED, color=ft.Colors.PRIMARY),
                                ft.Text(
                                    "Система векторного поиска по архивам форумов пользователей 1С",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ]
                        ),
                        ft.Row(
                            controls=[
                                self.query_field,
                                self.search_button,
                            ]
                        ),
                    ],
                ),
            )
        )

        return ft.Column(
            expand=True,
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                search_card,
                self.results_column,
            ],
        )

    def _on_search_clicked(self, e):
        query = (self.query_field.value or "").strip()
        self.current_results = self.search_fn(query)
        self._render_results()
        if hasattr(self.results_column, "page") and self.results_column.page:
            self.results_column.page.update()

    def _render_results(self):
        items = self.current_results
        cards = []

        if not items:
            cards.append(
                ft.Container(
                    alignment=ft.alignment.center,
                    padding=40,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(ft.Icons.SEARCH_OFF, size=48, color=ft.Colors.OUTLINE),
                            ft.Text("По вашему запросу ничего не найдено", size=16, weight=ft.FontWeight.W_500),
                            ft.Text("Попробуйте изменить формулировку поискового запроса", size=12, color=ft.Colors.OUTLINE),
                        ],
                    ),
                )
            )
        else:
            for rec in items[:10]:
                score = rec.get("score", 1.0)
                score_color = ft.Colors.GREEN if score >= 0.5 else ft.Colors.AMBER if score >= 0.25 else ft.Colors.BLUE_GREY

                has_code = rec.get("has_code", False)
                cfg = rec.get("configuration", "Общее")
                cat = rec.get("category", "Общее")
                sol = rec.get("solution", "")
                snippet = sol[:160] + "..." if len(sol) > 160 else sol
                if not snippet:
                    snippet = "Решение содержится в тексте обсуждения или внешних материалах."

                card = ft.Card(
                    content=ft.Container(
                        padding=12,
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Row(
                                            controls=[
                                                ft.Container(
                                                    content=ft.Text(cfg, size=11, color=ft.Colors.ON_SECONDARY_CONTAINER),
                                                    bgcolor=ft.Colors.SECONDARY_CONTAINER,
                                                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                                    border_radius=6,
                                                ),
                                                ft.Container(
                                                    content=ft.Text(cat, size=11, color=ft.Colors.ON_TERTIARY_CONTAINER),
                                                    bgcolor=ft.Colors.TERTIARY_CONTAINER,
                                                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                                    border_radius=6,
                                                ),
                                                ft.Icon(ft.Icons.CODE, size=16, color=ft.Colors.GREEN) if has_code else ft.Container(),
                                            ]
                                        ),
                                        ft.Row(
                                            controls=[
                                                ft.Text(f"Score: {score:.4f}", size=12, weight=ft.FontWeight.BOLD, color=score_color),
                                                ft.Container(
                                                    width=60,
                                                    height=6,
                                                    content=ft.ProgressBar(
                                                        value=score,
                                                        color=score_color,
                                                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                                                    ),
                                                ),
                                            ]
                                        ),
                                    ],
                                ),
                                ft.Text(
                                    rec.get("title_snippet", ""),
                                    weight=ft.FontWeight.W_600,
                                    size=13,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    f"Ответ/Решение: {snippet}",
                                    size=12,
                                    color=ft.Colors.OUTLINE,
                                    max_lines=3,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.END,
                                    controls=[
                                        ft.Text(f"Длина решения: {rec.get('solution_length', 0)} симв.", size=11, color=ft.Colors.OUTLINE),
                                        ft.OutlinedButton(
                                            content="Открыть решение и код",
                                            icon=ft.Icons.VISIBILITY,
                                            on_click=lambda e, item=rec: self.on_view_details(item),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )
                cards.append(card)

        self.results_column.controls = cards
