import pytest

from app.domain import Category, RenderError, Template, render, validate


def rules(t: Template) -> set[str]:
    return {v.rule for v in validate(t)}


def tpl(body: str, category: Category = Category.UTILITY, **kw) -> Template:
    return Template(kw.get("name", "order_update"), kw.get("language", "en"), category, body, kw.get("buttons", ()))


def test_valid_utility_template():
    assert validate(tpl("Hi {{1}}, your order {{2}} has shipped and arrives soon.")) == []


@pytest.mark.parametrize("name", ["Order", "1order", "order-update", ""])
def test_bad_names(name):
    assert "name_format" in rules(tpl("Hello there {{1}} friend", name=name))


def test_placeholder_gap():
    assert "placeholder_sequence" in rules(tpl("Hi {{1}}, order {{3}} is on its way to you."))


def test_placeholder_at_edges():
    assert "placeholder_edge" in rules(tpl("{{1}} your order is ready for pickup now"))
    assert "placeholder_edge" in rules(tpl("Your order is ready for pickup, {{1}}"))


def test_adjacent_placeholders():
    assert "placeholder_adjacent" in rules(tpl("Hello dear customer {{1}} {{2}} thanks for shopping with us"))


def test_density():
    assert "placeholder_density" in rules(tpl("Hi {{1}} and {{2}} ok"))


def test_body_too_long():
    assert "body_too_long" in rules(tpl("a " * 600))


def test_buttons():
    assert "too_many_buttons" in rules(tpl("Choose an option below please", buttons=("a", "b", "c", "d")))
    assert "duplicate_buttons" in rules(tpl("Choose an option below please", buttons=("Yes", "yes")))
    assert "button_text" in rules(tpl("Choose an option below please", buttons=("x" * 26,)))


def test_auth_rules():
    ok = tpl("Your verification code is {{1}}. Do not share it.", Category.AUTHENTICATION)
    assert validate(ok) == []
    assert "auth_no_urls" in rules(
        tpl("Your code is {{1}}, or log in at https://example.com today", Category.AUTHENTICATION)
    )
    assert "auth_one_code" in rules(tpl("Hello {{1}}, your code is {{2}} for now", Category.AUTHENTICATION))


def test_render():
    t = tpl("Hi {{1}}, order {{2}} shipped. Thanks {{1}}!")
    assert render(t, ["Ada", "A-17"]) == "Hi Ada, order A-17 shipped. Thanks Ada!"
    with pytest.raises(RenderError):
        render(t, ["Ada"])
    with pytest.raises(RenderError):
        render(t, ["Ada", " "])
