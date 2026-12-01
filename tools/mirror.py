#!/usr/bin/env python3
"""Save the published portfolio and its rendering dependencies for local hosting."""
import concurrent.futures
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin, urlsplit

SOURCE = "https://samueldemir.framer.website/"
SITE_URL = "https://samuel-demir.ch/"
SITE_TITLE = "Samuel Demir | Senior Data Engineer & Architect in Switzerland"
SITE_DESCRIPTION = (
    "Samuel Demir builds data platforms in Switzerland with Databricks, PySpark, Azure, and Terraform. "
    "Explore his CV, experience, and projects."
)
PROFILE_NAME = "Samuel Demir"
PROFILE_ALT = "Portrait of Samuel Demir"
OLD_PREVIEW_TAGS = re.compile(r'<meta (?:property="og:image"|name="twitter:image")[^>]*>')
FRAMER_SPINNER = "https://framerusercontent.com/images/pGiXYozQ3mE4cilNOItfe2L2fUA.svg"
ROOT = Path(__file__).resolve().parents[1]
HOSTS = {"framerusercontent.com", "app.framerstatic.com"}
ICONS = ["LinkedinLogo", "GithubLogo", "YoutubeLogo", "StackOverflowLogo"]
ICON_BASE = "https://framer.com/m/phosphor-icons/"
STACK_OVERFLOW_PROFILE = "https://stackoverflow.com/users/11247816/samuel-demir"
SOCIAL_ICON_COLOR = "var(--token-258ef8c7-ff75-4402-b09e-8e1423116f70, rgb(255, 255, 255))"
# https://github.com/simple-icons/simple-icons/blob/develop/icons/xing.svg
XING_ICON_PATH = (
    "M18.188 0c-.517 0-.741.325-.927.66 0 0-7.455 13.224-7.702 13.657.015.024 4.919 9.023 "
    "4.919 9.023.17.308.436.66.967.66h3.454c.211 0 .375-.078.463-.22.089-.151.089-.346-.009-.536"
    "l-4.879-8.916c-.004-.006-.004-.016 0-.022L22.139.756c.095-.191.097-.387.006-.535C22.056.078 "
    "21.894 0 21.686 0h-3.498zM3.648 4.74c-.211 0-.385.074-.473.216-.09.149-.078.339.02.531l2.34 "
    "4.05c.004.01.004.016 0 .021L1.86 16.051c-.099.188-.093.381 0 .529.085.142.239.234.45.234h3.461"
    "c.518 0 .766-.348.945-.667l3.734-6.609-2.378-4.155c-.172-.315-.434-.659-.962-.659H3.648v.016z"
)
SOCIAL_LINKS = {
    "XingLogo": {
        "id": "xing-profile",
        "href": "https://www.xing.com/profile/Samuel_Demir",
        "label": "XING profile",
        "viewBox": "-3 -3 30 30",
        "path": XING_ICON_PATH,
    },
    "GoldsmithLogo": {
        "id": "goldsmith-shop",
        "href": "https://www.thelittlegoldsmith.ch/de/",
        "label": "thelittlegoldsmith.ch",
        "viewBox": "-3 -3 30 30",
        "path": (
            "M4.5 5h15l3.1 5.1a1 1 0 0 1-.1 1.2l-9.8 10.4a1 1 0 0 1-1.4 0L1.5 11.3a1 1 0 0 1-.1-1.2L4.5 5Z"
            "M5.4 6.5 3.3 9.9h4.3l1.3-3.4H5.4Zm5.1 0-1.3 3.4h5.6l-1.3-3.4h-3Zm4.6 0 1.3 3.4h4.3l-2.1-3.4h-3.5Z"
            "M20.4 11.4h-4l-2.8 7.2 6.8-7.2Zm-5.6 0H9.2l2.8 7.3 2.8-7.3Zm-7.2 0h-4l6.8 7.2-2.8-7.2Z"
        ),
    },
}
SOCIAL_LINKS_CSS = """<style id="profile-social-links">
  .framer-TrwQM .framer-1hq5zni {
    container: profile-social-links / inline-size;
  }
  .framer-TrwQM .framer-1hq5zni > .framer-w8m347 {
    display: grid;
    grid-template-columns: repeat(6, 40px);
  }
  @container profile-social-links (width < 280px) {
    .framer-TrwQM .framer-1hq5zni > .framer-w8m347 {
      grid-template-columns: repeat(3, 40px);
    }
  }
</style>"""
URLS = re.compile(r'''https?://[^\s"'`<>\\)]+''')
RELATIVE = re.compile(r'''(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s*)(["'`])((?:\./|\.\./)[^"'`\s]+?\.(?:mjs|js|css|json)(?:\?[^"'`\s]*)?)\1''')
EXTENSIONS = {".mjs", ".js", ".css", ".json", ".png", ".jpg", ".jpeg",
              ".webp", ".svg", ".avif", ".gif", ".woff", ".woff2", ".ttf", ".mp4", ".webm", ".framercms", ".lottie"}
TEXT = {".mjs", ".js", ".css", ".json", ".svg", ".html"}
PORTFOLIO_NAMESPACE = re.compile(
    r'(?<![A-Za-z0-9])(?:'
    r'framer(?=[A-Z_:-]|/(?:appear|handover|page-link|asset-reference)\b|\.sharedEnum\b)'
    r'|Framer(?!(?:Logo|X)\b)(?=[A-Za-z_]))'
)
PORTFOLIO_NAMES = {
    "hasFramerEventListener": "hasPortfolioEventListener",
    "data-frameruni-stop-scroll": "data-portfolio-stop-scroll",
    "--extracted-r6o4lv": "--portfolio-local-text-color",
    "--token-3070d1e9-55ad-46ca-8fcd-c68fdb4c3fdb": "--portfolio-color-accent",
    "--token-258ef8c7-ff75-4402-b09e-8e1423116f70": "--portfolio-color-text",
    "--token-bbcd8ba6-eefc-47f9-82b5-ceb71d01e538": "--portfolio-color-text-muted",
    "--token-c03152af-9434-4e53-80cd-af36712693e7": "--portfolio-color-gray",
    "--token-2acf4abc-de2f-45fb-8e9f-cc40931c3995": "--portfolio-color-black",
    "--token-f5699af5-6638-41ee-8fe5-f53419a78039": "--portfolio-color-white",
    "--token-d532e80f-3585-40d1-971c-f36951f35081": "--portfolio-color-surface",
    "--token-a5a7a22a-7a89-4fa5-a31f-47461818f88c": "--portfolio-color-surface-raised",
    "--token-1bf0949b-5e7f-4a62-90c7-2a66478a97eb": "--portfolio-color-border",
}


def rename_portfolio_identifiers(text):
    # The HTML, styles and bundled scripts share selectors, animation hooks and metadata keys.
    # Keep upstream URLs, package names and the FramerLogo icon name as provided.
    text = PORTFOLIO_NAMESPACE.sub(lambda match: "Portfolio" if match[0][0].isupper() else "portfolio", text)
    for original, renamed in PORTFOLIO_NAMES.items():
        text = text.replace(original, renamed)
    return text


def normalize(url):
    return html.unescape(url)


def supported(url):
    p = urlsplit(url)
    if url in {ICON_BASE + icon + ".js@0.0.57" for icon in ICONS}:
        return True
    return (p.netloc in HOSTS and Path(p.path).suffix in EXTENSIONS
            and not any(c in url for c in "{}$"))


def destination(url):
    if url == SOURCE:
        return ROOT / "index.html"
    p = urlsplit(url)
    path = Path("assets") / p.netloc / p.path.lstrip("/")
    if path.name.endswith(".js@0.0.57"):
        path = path.with_name(path.name.replace(".js@0.0.57", ".mjs"))
    if p.query:
        digest = hashlib.sha256(p.query.encode()).hexdigest()[:12]
        path = path.with_name(path.stem + "--" + digest + path.suffix)
    if ".." in path.parts:
        raise ValueError("Invalid asset path")
    return ROOT / path


def references(text, origin):
    refs = [(m.group(), normalize(m.group())) for m in URLS.finditer(text)]
    if urlsplit(origin).path.endswith((".mjs", ".js", ".css")):
        refs += [(m.group(2), urljoin(origin, m.group(2))) for m in RELATIVE.finditer(text)]
        # Framer constructs collection URLs from its original virtual module URL.
        for m in re.finditer(r'''new URL\(`([^`]+\.framercms)`,`(https://[^`]+)`\)\.href\.replace\(`/modules/`,`/cms/`\)''', text):
            collection = urljoin(m.group(2), m.group(1)).replace("/modules/", "/cms/")
            refs.append((collection, collection))
    return [(raw, url) for raw, url in refs if supported(url)]


def remove_framer_extras(text, filename):
    if filename == "index.html":
        text = re.sub(r'(?m)^[ \t]*<!-- (?:Made in Framer|Published |(?:Start|End) of (?:head|body)(?:Start|End))[^\n]*-->\n', '', text)
        text = re.sub(r'(?m)^[ \t]*<meta name="(?:generator|framer-search-index(?:-fallback)?)"[^>]*>\n', '', text)
        text = re.sub(r'<script\b[^>]*src="https://events\.framer\.com/[^>]*>\s*</script>', '', text)
        text = re.sub(r'<script>[^<]*__framer_force_showing_editorbar_since[^<]*</script>', '', text)
        text = re.sub(r'<script>!function\(\)\{var w="framer_variant";[\s\S]*?</script>', '', text)
        text = re.sub(r'(?m)^[ \t]*<div id="__framer-badge-container">[^\n]*</div>\n', '', text)
        text = re.sub(r'@supports \(z-index:calc\(infinity\)\)\{#__framer-badge-container\{[^{}]*\}\}', '', text)
        text = re.sub(r'#__framer-badge-container\{[^{}]*\}|\.framer-ChluH \.framer-(?:ay1wve|nfkld1)\{[^{}]*\}', '', text)
        text = text.replace(' data-redirect-timezone="1"', '').replace(' data-framer-generated-canonical', '')
        return text.replace(SOURCE, SITE_URL)

    text = re.sub(r'(?m)^//[#@] sourceMappingURL=[^\n]*\n?', '', text)
    if filename.startswith("script_main."):
        text = re.sub(r'\(function\(\)\{[^\n]*?getElementById\(`__framer-badge-container`\)[^\n]*?\}\)\(\)', '', text)
        text = re.sub(r',siteCanonicalURL:`[^`]+`,EditorBar:[^\n]*?,adaptLayoutToTextDirection:', ',adaptLayoutToTextDirection:', text)
        text = re.sub(r',loadSnippetsModule:new \w+\(\(\)=>import\(`[^`]+`\)\)', '', text)
        text = re.sub(r'function U\(\)\{X&&t\.__framer_events\.push\(arguments\)\}', '', text)
        text = re.sub(r';U\(r\?`published_site_load_recoverable_error`:[^\n]*?\}\)\}try\{', '}try{', text)
        text = re.sub(r't!==void 0&&\(async\(\)=>\{let e=G\[a\],[^\n]*?`framer:pageview`[^\n]*?\}\)\(\);', '', text)
        text = text.replace('t.__framer_events=t.__framer_events||[],', '')
        text = text.replace('editorBarDisableFrameAncestorsSecurity:!1,', '')
        text = re.sub(
            r'if\(r\)\{if\(console\.warn\(`Caught a recoverable error\.[^`]*`,e,i\),Math\.random\(\)>\.01\)return\}'
            r'else console\.error\(`Caught a fatal error\.[^`]*`,e,i\)',
            'if(r)console.warn(`Could not hydrate the page.`,e,i);else console.error(`Could not initialize the page.`,e,i)', text,
        )
        text = text.replace('B as t,D as n,F as r,P as i,R as a,S as o,T as s,_ as c,a as l,b as u,d,g as f,h as p,i as m,k as h,n as g,r as _,t as v,y,z as b',
                            'B as t,P as i,R as a,T as s,a as l,d,n as g,r as _,t as v,z as b')
        text = text.replace('B as x,G as S,H as C,J as w,St as T,V as E,W as D,X as O,Z as k,dt as A,et as j,f as ee,h as te,ht as M,m as N,ot as P,rt as F,s as I,tt as L,u as R,xt as z,z as B',
                            'B as x,G as S,H as C,J as w,V as E,W as D,X as O,Z as k,et as j,h as te,m as N,rt as F,s as I,tt as L,u as R,xt as z,z as B')
    elif filename.startswith("shared-lib."):
        text = re.sub(r'`\.framer-ChluH \.framer-(?:ay1wve|nfkld1) \{[^{}]*\}`,', '', text)
        text = re.sub(r'async function Wp\(e,t,n\)\{[^\n]*?export\{Vp as a,', 'export{Vp as a,', text)
        for export in ('qp as i,', 'Wp as n,', 'Yp as r,', 'Jp as t,'):
            text = text.replace(export, '')
    elif filename in {f"{icon}.mjs" for icon in ICONS}:
        text = text.replace(' * Learn More: https://www.framer.com/asset-urls\n', '')
    return text


def download(url):
    target = destination(url)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Keep original bytes separately until every dependency is discovered.
    fetched = subprocess.run(["curl", "--fail", "--location", "--silent", "--show-error",
                              "--retry", "2", "--max-time", "90", url], capture_output=True)
    if fetched.returncode:
        error = fetched.stderr.decode().strip()
        # The published bundle still references this retired loading icon.
        if url != FRAMER_SPINNER or not error.endswith("404") or not target.is_file():
            raise RuntimeError(f"{url}: {error}")
        print("Using the saved Framer loading icon", flush=True)
        data = target.read_bytes()
    else:
        data = fetched.stdout
    if target.suffix in TEXT:
        text = remove_framer_extras(data.decode("utf-8").replace('\r\n', '\n'), target.name)
        if target.name == "index.html":
            text = OLD_PREVIEW_TAGS.sub('', text)
        elif target.name.startswith('shared-lib.'):
            text = update_route_metadata(text)
        return url, text.encode("utf-8"), references(text, url)
    if target.suffix == ".framercms":
        return url, data, references(data.decode("latin1"), url)
    return url, data, []


def customize_portfolio(text, filename):
    if filename == "index.html":
        text = re.sub(
            r'(<a\b[^<>]*href="https://www\.dropbox\.com/[^"<>]*/lebenslauf_samuel_demir\.pdf[^"<>]*") rel(?=>)',
            r'\1 target="_blank" rel="noopener noreferrer"', text,
        )
        text = re.sub(
            r'<!--\$--><a\b[^<>]*data-framer-name="Built In"[^<>]*>'
            r'<div\b[^<>]*data-framer-name="Built In Logo"[^<>]*></div></a><!--/\$-->', '', text,
        )
    elif filename.startswith("shared-lib."):
        text = text.replace(
            'nodeId:`JyGMxwMno`,openInNewTab:!1,relValues:[]',
            'nodeId:`JyGMxwMno`,openInNewTab:typeof b===`string`&&b.includes(`/lebenslauf_samuel_demir.pdf?`),relValues:[]',
        )
        text = re.sub(
            r'/\*#__PURE__\*/\s*\w+\(\w+,\{href:`https://framer\.com/`,[^\n]*?'
            r'"data-framer-name":`Built In Logo`[^}]*\}\)\}\)\}\),', '', text,
        )
    return add_social_links(text, filename)


def add_social_links(text, filename):
    if SOCIAL_LINKS["GoldsmithLogo"]["href"] in text:
        return text
    stack_overflow = re.escape(STACK_OVERFLOW_PROFILE)

    if filename == "index.html":
        button = (
            r'<div class="framer-rjxmoh-container"><!--\$--><a\b[^<>]*href="'
            + stack_overflow + r'"[^<>]*><div\b[^<>]*><div style="display:contents"></div></div></a><!--/\$--></div>'
        )

        def render_link(template, link):
            icon = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{link["viewBox"]}" aria-hidden="true" '
                f'focusable="false" width="20" height="20" fill="{SOCIAL_ICON_COLOR}">'
                f'<path d="{link["path"]}" fill-rule="evenodd"></path></svg>'
            )
            return (template.replace(STACK_OVERFLOW_PROFILE, html.escape(link["href"]))
                    .replace('aria-label="Social Link"', f'aria-label="{html.escape(link["label"])}"')
                    .replace('target="_blank"', 'target="_blank" rel="noopener noreferrer"')
                    .replace('<div style="display:contents"></div>', f'<div style="display:contents">{icon}</div>'))

        text = re.sub(button, lambda m: m.group() + ''.join(render_link(m.group(), link) for link in SOCIAL_LINKS.values()), text)
        return text.replace('</head>', SOCIAL_LINKS_CSS + '\n</head>', 1)

    if filename.startswith("shared-lib."):
        # Reuse the neighboring button's layout and assign a distinct Framer node ID.
        button = (
            r'/\*#__PURE__\*/ h\(z,\{height:40,width:`40px`,(?:(?!/\*#__PURE__\*/)[^\n])*?'
            r'\},y,w\),children:/\*#__PURE__\*/ h\(Oe,\{className:`framer-rjxmoh-container`,'
            r'[^\n]*?FMLNTD1Dj:`' + stack_overflow + r'`,foCNdHmvV:`StackOverflowLogo`,[^\n]*?width:`100%`\}\)\}\)\}\)'
        )

        def append_component(match):
            original = match.group()
            return original + ''.join(
                ',' + original.replace(STACK_OVERFLOW_PROFILE, link["href"])
                .replace('`StackOverflowLogo`', f'`{name}`').replace('vsF8jda5h', link["id"])
                for name, link in SOCIAL_LINKS.items()
            )

        text = re.sub(button, append_component, text)
        icons = {name: {key: link[key] for key in ("label", "viewBox", "path")} for name, link in SOCIAL_LINKS.items()}
        text = f'const customSocialIcons={json.dumps(icons, separators=(",", ":"))};\n' + text
        text = text.replace('}=Bl(e),{baseVariant:', '}=Bl(e),customSocialIcon=customSocialIcons[c],{baseVariant:', 1)
        text = text.replace(
            'href:u,nodeId:`FvH5DUUkQ`',
            'href:u,nodeId:`FvH5DUUkQ`,...(customSocialIcon?{openInNewTab:!0,relValues:[`noopener`,`noreferrer`]}:{})',
        )
        text = text.replace('"aria-label":`Social Link`', '"aria-label":customSocialIcon?.label??`Social Link`')
        icon = (
            'h(`div`,{style:{display:`contents`},children:h(`svg`,{xmlns:`http://www.w3.org/2000/svg`,'
            'viewBox:customSocialIcon.viewBox,"aria-hidden":`true`,focusable:`false`,width:20,height:20,'
            f'fill:`{SOCIAL_ICON_COLOR}`,children:h(`path`,{{d:customSocialIcon.path,fillRule:`evenodd`}})}})}})'
        )
        return text.replace(
            'children:/*#__PURE__*/ h(Dl,{color:',
            f'children:customSocialIcon?{icon}:/*#__PURE__*/ h(Dl,{{color:', 1,
        )

    return text


def add_page_metadata(text):
    if 'id="site-structured-data"' in text:
        return text
    portrait = re.search(r'<img\b[^>]*alt="Profile Image"[^>]*>', text).group()
    srcset = re.search(r'\bsrcset="([^"]+)"', portrait)
    image_source = re.search(r'([^\s,]+)\s+1024w(?:\s*,|\s*$)', srcset[1]) if srcset else None
    image_path = image_source[1] if image_source else re.search(r'\bsrc="([^"]+)"', portrait)[1]
    image_url = urljoin(SITE_URL, html.unescape(image_path))

    profile = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": SITE_URL + "#website", "url": SITE_URL, "name": PROFILE_NAME},
            {
                "@type": "ProfilePage",
                "@id": SITE_URL + "#profile",
                "url": SITE_URL,
                "name": SITE_TITLE,
                "description": SITE_DESCRIPTION,
                "isPartOf": {"@id": SITE_URL + "#website"},
                "mainEntity": {
                    "@type": "Person",
                    "@id": SITE_URL + "#samuel-demir",
                    "name": PROFILE_NAME,
                    "url": SITE_URL,
                    "jobTitle": "Senior Data Engineer/Architect",
                    "image": image_url,
                    "sameAs": [
                        "https://www.linkedin.com/in/samuel-demir-103b97182",
                        "https://github.com/samueldemir",
                        SOCIAL_LINKS["XingLogo"]["href"],
                    ],
                },
            },
        ],
    }
    text = re.sub(
        r'<title>[^<]*</title>',
        lambda _: f'<title>{html.escape(SITE_TITLE)}</title>\n'
                  '    <link rel="icon" type="image/png" sizes="96x96" href="/favicon.png">',
        text, count=1,
    )
    for key, value in (
        ('name="description"', SITE_DESCRIPTION),
        ('property="og:title"', SITE_TITLE),
        ('property="og:description"', SITE_DESCRIPTION),
        ('name="twitter:title"', SITE_TITLE),
        ('name="twitter:description"', SITE_DESCRIPTION),
    ):
        text = re.sub(rf'(<meta {key} content=")[^"]*(")',
                      lambda m: m[1] + html.escape(value) + m[2], text, count=1)
    text = OLD_PREVIEW_TAGS.sub('', text)
    preview_tags = '\n    '.join(
        f'<meta {key} content="{html.escape(value)}">'
        for key, value in (
            ('property="og:site_name"', PROFILE_NAME),
            ('property="og:image"', image_url),
            ('property="og:image:alt"', PROFILE_ALT),
            ('name="twitter:image"', image_url),
            ('name="twitter:image:alt"', PROFILE_ALT),
        )
    )
    structured_data = json.dumps(profile, ensure_ascii=False, indent=2)
    return re.sub(
        r'<meta name="twitter:description"[^>]*>',
        lambda m: f'{m[0]}\n    {preview_tags}\n'
                  f'    <script type="application/ld+json" id="site-structured-data">\n'
                  f'{structured_data}\n    </script>',
        text, count=1,
    )


def update_route_metadata(text):
    # The runtime sets the title again after hydration.
    return re.sub(
        r'description:`[^`]*`,(favicon:`[^`]*`,robots:`max-image-preview:large`),socialImage:`[^`]*`,title:`[^`]*`',
        lambda m: f'description:{json.dumps(SITE_DESCRIPTION)},{m[1]},'
                  'socialImage:globalThis.document?.querySelector(\'meta[property="og:image"]\')?.content,'
                  f'title:{json.dumps(SITE_TITLE)}',
        text, count=1,
    )


def improve_page_semantics(text, filename):
    if filename == "index.html":
        text = add_page_metadata(text)
        headings = (
            ('h1', 'p', r'Based in Switzerland, AG\.', None),
            ('h2', 'p', PROFILE_NAME, None),
            ('p', 'h2', r'Experience|Education|Contact', None),
            ('p', 'h2', r'Projects/Certificates', 'Projects and Certifications'),
            ('p', 'h2', r'Stakes', 'Technology Stack'),
            ('h2', 'h3', r"Let's\s+Get in Touch!", None),
        )
        for old_tag, new_tag, label, replacement in headings:
            pattern = rf'<{old_tag}(\s+[^<>]+)>(\s*)({label})(\s*)</{old_tag}>'
            text = re.sub(pattern, lambda m: f'<{new_tag}{m[1]}>{m[2]}{replacement or m[3]}{m[4]}</{new_tag}>', text)
        text = text.replace('alt="Profile Image"', f'alt="{PROFILE_ALT}"')
    elif filename.startswith('shared-lib.'):
        text = text.replace('alt:`Profile Image`', f'alt:`{PROFILE_ALT}`')
        for old_tag, new_tag, label in (
            ('`h1`', '`p`', 'Based in Switzerland, AG.'),
            ('x.h2', 'x.p', PROFILE_NAME),
            ('x.p', 'x.h2', 'Experience'),
            ('`h2`', '`h3`', "Let's Get in Touch!"),
        ):
            # Each component's label belongs to its immediate element props.
            pattern = (
                rf'h\({re.escape(old_tag)},(\{{className:`portfolio-styles-preset-[^`]+`'
                rf'(?:(?!children:)[^\n])*?children:`{re.escape(label)}`\}})'
            )
            text = re.sub(pattern, lambda m: f'h({new_tag},{m[1]}', text)
        text = text.replace('LBaLTRAOi:`Projects/Certificates`', 'LBaLTRAOi:`Projects and Certifications`')
        text = text.replace('LBaLTRAOi:`Stakes`', 'LBaLTRAOi:`Technology Stack`')
    else:
        return text

    for preset, tags in (('k1qw7j', 'h1,p'), ('1uyq275', 'h2,h3,p'), ('67h40l', 'p,h2')):
        selector = f'.portfolio-styles-preset-{preset}.rich-text-wrapper '
        text = text.replace(selector + tags.split(',')[0], selector + f':is({tags})')
    return text


def main():
    originals = {}
    pending = [SOURCE] + [ICON_BASE + icon + ".js@0.0.57" for icon in ICONS]
    seen = set(pending)
    while pending:
        next_batch = set()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            for url, data, refs in pool.map(download, sorted(pending)):
                originals[url] = (data, refs)
                for _, dependency in refs:
                    if dependency not in seen:
                        seen.add(dependency)
                        next_batch.add(dependency)
        print(f"Downloaded {len(originals)} resources; {len(next_batch)} remaining", flush=True)
        pending = next_batch

    for url, (data, refs) in originals.items():
        target = destination(url)
        if target.suffix in TEXT:
            text = data.decode("utf-8")
            replacements = {}
            for raw, dependency in refs:
                relative = os.path.relpath(destination(dependency), target.parent).replace(os.sep, "/")
                if not relative.startswith("."):
                    relative = "./" + relative
                if urlsplit(url).path.endswith(".mjs") and raw.startswith("https://"):
                    # Published modules store asset URLs in template literals.
                    # Resolve against the module, not the page URL, after hydration.
                    relative = "${new URL(" + json.dumps(relative) + ",import.meta.url).href}"
                replacements[raw] = relative
            # One pass avoids replacing a shorter URL inside its responsive variants.
            if replacements:
                pattern = re.compile("|".join(re.escape(s) for s in sorted(replacements, key=len, reverse=True)))
                text = pattern.sub(lambda m: replacements[m.group()], text)
            if url == SOURCE:
                text = re.sub(r'(?m)^[ \t]+$', '', text)
            # This custom component requests a nonexistent Google Fonts family.
            # It already falls back to the existing fonts on the published site.
            if target.suffix in {".mjs", ".js"}:
                text = text.replace("https://fonts.googleapis.com/css2?family=Clash+Grotesk:wght@400;500;600;700&display=swap", "data:text/css,")
            if "shared-lib." in target.name:
                base = os.path.relpath(ROOT / "assets/framer.com/m/phosphor-icons", target.parent).replace(os.sep, "/") + "/"
                text = text.replace(ICON_BASE, "${new URL(" + json.dumps(base) + ",import.meta.url).href}")
                text = text.replace(".js@0.0.57`", ".mjs`")
            text = customize_portfolio(text, target.name)
            text = rename_portfolio_identifiers(text)
            data = improve_page_semantics(text, target.name).encode("utf-8")
        elif target.suffix == ".framercms":
            # CMS records contain length-prefixed JSON image objects. Update both
            # the JSON and its byte length so Framer's binary decoder stays valid.
            for match in reversed(list(re.finditer(rb'\{"src":.*?\}', data))):
                start, end = match.span()
                original = match.group()
                if int.from_bytes(data[start-4:start], "big") != len(original):
                    raise ValueError("Unexpected CMS image encoding")
                image = json.loads(original)
                source = normalize(image["src"])
                image["src"] = "./" + destination(source).relative_to(ROOT).as_posix()
                if "srcSet" in image:
                    image["srcSet"] = URLS.sub(
                        lambda m: "./" + destination(normalize(m.group())).relative_to(ROOT).as_posix(),
                        image["srcSet"],
                    )
                updated = json.dumps(image, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                data = data[:start-4] + len(updated).to_bytes(4, "big") + updated + data[end:]
        target.write_bytes(data)

    manifest = [{"source": url, "local": str(destination(url).relative_to(ROOT)),
                 "bytes": destination(url).stat().st_size} for url in sorted(originals)]
    (ROOT / "assets" / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Saved {len(manifest)} resources to {ROOT}")


if __name__ == "__main__":
    main()
