import re

import website


def built():
    pages = {name: website.page(page) for name, page in WRITTEN.items()}
    return {
        **pages,
        **{page["path"]: website.doc(page["name"]) for page in website.docs()},
    }


WRITTEN = {"/": "home", "/privacy": "privacy", "/terms": "terms"}


def test_every_link_leads_to_a_page_or_a_file():
    pages = built()
    for path, body in pages.items():
        for link in re.findall(r'(?:href|src)="(/[^"#]*)', body):
            known = link in pages or link == "/invite"
            assert known or (website.ROOT / link[1:]).is_file(), f"{link} on {path}"


def test_every_link_within_a_page_has_its_heading():
    for path, body in built().items():
        for anchor in re.findall(r'href="#([^"]+)"', body):
            assert f'id="{anchor}"' in body, f"#{anchor} on {path}"


def test_sitemap_and_llms_list_every_page():
    for path in built():
        assert f"<loc>{website.URL}{path}</loc>" in website.sitemap()
    for page in website.docs():
        assert f"({website.URL}{page['path']})" in website.llms()


def test_pages_tell_search_engines_their_address_and_result_pages_stay_out():
    assert f'<link rel="canonical" href="{website.URL}/docs/setup">' in website.doc(
        "setup"
    )
    assert '<meta name="robots" content="noindex">' in website.result(
        "Title", "Content"
    )


def test_unknown_documentation_page_is_not_found():
    assert website.doc("missing") is None


def test_counts_are_shown_with_thousands_separators():
    website.counts.update(servers=839, accounts=17047)
    assert '<b data-count="accounts">17,047</b>' in website.page("home")
