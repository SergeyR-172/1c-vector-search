import flet as ft

from search_engine import VectorSearchEngine
from views.search_view import SearchView


def main(page: ft.Page):
    page.title = "Система векторного поиска по архивам форумов 1С"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.window_width = 1280
    page.window_height = 850
    page.window_min_width = 900
    page.window_min_height = 650

    search_engine = VectorSearchEngine()

    def open_details(rec: dict):
        sol_text = rec.get("solution", "")
        if "```" not in sol_text and any(kw in sol_text for kw in ["ВЫБРАТЬ", "Процедура", "КонецПроцедуры", "Функция", "КонецФункции"]):
            sol_markdown = f"```1c\n{sol_text}\n```"
        else:
            sol_markdown = sol_text if sol_text else "Решение приведено в обсуждении или внешних материалах."

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.CODE if rec.get("has_code") else ft.Icons.CHAT, color=ft.Colors.PRIMARY),
                            ft.Text("Карточка решения 1С", size=16, weight=ft.FontWeight.BOLD),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ft.Container(
                                content=ft.Text(rec.get("configuration", ""), size=12, color=ft.Colors.ON_PRIMARY_CONTAINER),
                                bgcolor=ft.Colors.PRIMARY_CONTAINER,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                                border_radius=8,
                            ),
                            ft.Container(
                                content=ft.Text(rec.get("category", ""), size=12, color=ft.Colors.ON_SECONDARY_CONTAINER),
                                bgcolor=ft.Colors.SECONDARY_CONTAINER,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                                border_radius=8,
                            ),
                        ]
                    ),
                ],
            ),
            content=ft.Container(
                width=780,
                height=520,
                content=ft.Column(
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.Container(
                            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            padding=10,
                            border_radius=8,
                            content=ft.Row(
                                wrap=True,
                                spacing=16,
                                controls=[
                                    ft.Text(f"Источник: {rec.get('source', '')}", size=12, weight=ft.FontWeight.W_500),
                                    ft.Text(f"Код 1С: {'Да' if rec.get('has_code') else 'Нет'}", size=12, color=ft.Colors.GREEN if rec.get("has_code") else ft.Colors.OUTLINE),
                                    ft.Text(f"Внешние ссылки: {'Да' if rec.get('has_link') else 'Нет'}", size=12, color=ft.Colors.BLUE if rec.get("has_link") else ft.Colors.OUTLINE),
                                    ft.Text(f"Длина решения: {rec.get('solution_length', 0)} симв.", size=12),
                                    ft.Text(f"Score: {rec.get('score', 1.0):.4f}", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                                ],
                            ),
                        ),
                        ft.Text("Постановка проблемы / Вопрос разработчика:", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                        ft.Container(
                            bgcolor=ft.Colors.SURFACE_CONTAINER,
                            padding=12,
                            border_radius=8,
                            content=ft.Markdown(value=rec.get("prompt", "")),
                        ),
                        ft.Text("Принятое решение / Исходный код 1С:", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN),
                        ft.Container(
                            bgcolor=ft.Colors.SURFACE_CONTAINER,
                            padding=12,
                            border_radius=8,
                            content=ft.Markdown(value=sol_markdown),
                        ),
                        ft.Text("Обсуждение и ход рассуждений:", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE) if rec.get("think_process") else ft.Container(),
                        ft.Container(
                            bgcolor=ft.Colors.SURFACE_CONTAINER,
                            padding=12,
                            border_radius=8,
                            content=ft.Text(rec.get("think_process", ""), size=12),
                        ) if rec.get("think_process") else ft.Container(),
                    ],
                ),
            ),
            actions=[
                ft.FilledButton(content="Закрыть", on_click=lambda e: page.pop_dialog()),
            ],
        )
        page.show_dialog(dlg)

    search_view = SearchView(
        search_fn=search_engine.search,
        on_view_details=open_details,
    )

    page.add(
        ft.Container(
            expand=True,
            padding=16,
            content=search_view.build_ui(),
        )
    )
    page.update()


if __name__ == "__main__":
    ft.run(main)
