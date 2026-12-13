//! OPDS catalogue parsing: a catalogue document handed over as bytes. Nothing is ever fetched.

mod entities;
mod guard;
mod json;

/// Caps for untrusted catalogue documents.
const MAX_OPDS_BYTES: usize = 16 * 1024 * 1024;
const MAX_OPDS_ENTRIES: usize = 10_000;
const MAX_FIELD_CHARS: usize = 8_192;

#[derive(Debug, Clone, Default, PartialEq)]
pub struct OpdsLink {
    pub rel: String,
    pub href: String,
    pub media_type: Option<String>,
    pub title: Option<String>,
}

#[derive(Debug, Clone, Default, PartialEq)]
pub struct OpdsEntry {
    pub id: String,
    pub title: String,
    pub authors: Vec<String>,
    pub summary: Option<String>,
    pub language: Option<String>,
    pub publisher: Option<String>,
    pub issued: Option<String>,
    pub updated: Option<String>,
    pub categories: Vec<String>,
    /// Acquisition links (`rel` contains `acquisition`).
    pub acquisitions: Vec<OpdsLink>,
    /// Cover / thumbnail image hrefs, when declared.
    pub cover: Option<String>,
    pub thumbnail: Option<String>,
    /// Navigation link to a sub-catalogue, when this entry is a
    /// shelf rather than a book.
    pub navigation: Option<String>,
}

#[derive(Debug, Clone, Default, PartialEq)]
pub struct OpdsCatalog {
    pub id: String,
    pub title: String,
    pub updated: Option<String>,
    pub links: Vec<OpdsLink>,
    pub entries: Vec<OpdsEntry>,
    /// `opensearch:totalResults`, when declared.
    pub total_results: Option<u64>,
}

fn local_name(name: &str) -> String {
    name.rsplit(':').next().unwrap_or("").to_string()
}

fn attr(e: &quick_xml::events::BytesStart, key: &str) -> Option<String> {
    for a in e.attributes().flatten() {
        if local_name(a.key.as_ref()) == key {
            return Some(a.value.chars().take(MAX_FIELD_CHARS).collect());
        }
    }
    None
}

/// Parse an OPDS catalogue document: 1.x Atom XML, or 2.0
/// JSON (detected by the leading `{`). Acquisition
/// hrefs are returned as written; resolving or fetching them is
/// the host's job — this core does no network access.
pub fn parse_opds_catalog(bytes: &[u8]) -> Result<OpdsCatalog, String> {
    crate::guard::guard_string(|| {
        if bytes.len() > MAX_OPDS_BYTES {
            return Err("opds catalog too large".to_string());
        }
        // OPDS 2.0 feeds are JSON; OPDS 1.x feeds are Atom XML.
        if bytes.iter().find(|b| !b.is_ascii_whitespace()) == Some(&b'{') {
            return parse_opds2_catalog(bytes);
        }
        let text = String::from_utf8_lossy(bytes);
        let mut reader = quick_xml::Reader::from_str(&text);
        reader.config_mut().trim_text(false);
        let mut catalog = OpdsCatalog::default();
        let mut entry: Option<OpdsEntry> = None;
        let mut in_author = false;
        // (element local name, accumulated text)
        let mut capture: Option<(String, String)> = None;
        loop {
            match reader.read_event() {
                Ok(quick_xml::events::Event::Start(e)) => {
                    let name = local_name(e.name().as_ref());
                    match name.as_str() {
                        "entry" => {
                            if catalog.entries.len() >= MAX_OPDS_ENTRIES {
                                return Err("opds entry count".to_string());
                            }
                            entry = Some(OpdsEntry::default());
                        }
                        "author" => in_author = true,
                        "link" => push_link(&mut catalog, &mut entry, &e),
                        "category" => {
                            if let (Some(en), Some(term)) = (&mut entry, attr(&e, "term")) {
                                if en.categories.len() < 256 {
                                    en.categories.push(term);
                                }
                            }
                        }
                        _ => capture = Some((name, String::new())),
                    }
                }
                Ok(quick_xml::events::Event::Empty(e)) => {
                    let name = local_name(e.name().as_ref());
                    if name == "link" {
                        push_link(&mut catalog, &mut entry, &e);
                    } else if name == "category" {
                        if let (Some(en), Some(term)) = (&mut entry, attr(&e, "term")) {
                            if en.categories.len() < 256 {
                                en.categories.push(term);
                            }
                        }
                    }
                }
                Ok(quick_xml::events::Event::Text(t)) => {
                    if let Some((_, buf)) = &mut capture {
                        if buf.len() < MAX_FIELD_CHARS * 4 {
                            buf.push_str(&crate::entities::decode_entities(&t));
                        }
                    }
                }
                Ok(quick_xml::events::Event::GeneralRef(t)) => {
                    if let Some((_, buf)) = &mut capture {
                        buf.push_str(&crate::entities::decode_entities(&format!("&{};", &*t)));
                    }
                }
                Ok(quick_xml::events::Event::CData(t)) => {
                    if let Some((_, buf)) = &mut capture {
                        if buf.len() < MAX_FIELD_CHARS * 4 {
                            buf.push_str(&t);
                        }
                    }
                }
                Ok(quick_xml::events::Event::End(e)) => {
                    let name = local_name(e.name().as_ref());
                    if name == "entry" {
                        if let Some(en) = entry.take() {
                            catalog.entries.push(en);
                        }
                        capture = None;
                        continue;
                    }
                    if name == "author" {
                        in_author = false;
                    }
                    if let Some((cap_name, buf)) = capture.take() {
                        if cap_name == name {
                            let value: String = buf.trim().chars().take(MAX_FIELD_CHARS).collect();
                            assign_field(&mut catalog, &mut entry, in_author, &name, value);
                        } else {
                            capture = Some((cap_name, buf));
                        }
                    }
                }
                Ok(quick_xml::events::Event::Eof) => break,
                Err(err) => return Err(format!("opds xml: {err}")),
                _ => {}
            }
        }
        Ok(catalog)
    })
}

fn push_link(
    catalog: &mut OpdsCatalog,
    entry: &mut Option<OpdsEntry>,
    e: &quick_xml::events::BytesStart,
) {
    let Some(href) = attr(e, "href") else { return };
    let link = OpdsLink {
        rel: attr(e, "rel").unwrap_or_default(),
        href: href.clone(),
        media_type: attr(e, "type"),
        title: attr(e, "title"),
    };
    match entry {
        None => {
            if catalog.links.len() < 1024 {
                catalog.links.push(link);
            }
        }
        Some(en) => {
            if link.rel.contains("acquisition") {
                if en.acquisitions.len() < 256 {
                    en.acquisitions.push(link);
                }
            } else if link.rel.ends_with("/image/thumbnail") {
                en.thumbnail = Some(href);
            } else if link.rel.ends_with("/image") {
                en.cover = Some(href);
            } else if link
                .media_type
                .as_deref()
                .is_some_and(|t| t.contains("opds-catalog"))
                || link.rel == "subsection"
            {
                en.navigation = Some(href);
            }
        }
    }
}

fn assign_field(
    catalog: &mut OpdsCatalog,
    entry: &mut Option<OpdsEntry>,
    in_author: bool,
    name: &str,
    value: String,
) {
    if value.is_empty() {
        return;
    }
    match entry {
        None => match name {
            "id" => catalog.id = value,
            "title" => catalog.title = value,
            "updated" => catalog.updated = Some(value),
            "totalResults" => catalog.total_results = value.parse().ok(),
            _ => {}
        },
        Some(en) => match name {
            "id" => en.id = value,
            "title" => en.title = value,
            "name" if in_author => {
                if en.authors.len() < 256 {
                    en.authors.push(value);
                }
            }
            "summary" | "content" => en.summary = Some(value),
            "language" => en.language = Some(value),
            "publisher" => en.publisher = Some(value),
            "issued" | "published" => en.issued = Some(value),
            "updated" => en.updated = Some(value),
            _ => {}
        },
    }
}

// ---------- OPDS 2.0 (JSON) ----------

/// Parse an OPDS 2.0 catalogue feed (`application/opds+json`,
/// Readium Web Publication Manifest model) into the same
/// [`OpdsCatalog`] shape as OPDS 1.x. Navigation links and
/// group publications are flattened into entries; acquisition,
/// cover and thumbnail links keep their roles. Nothing is
/// fetched.
pub fn parse_opds2_catalog(bytes: &[u8]) -> Result<OpdsCatalog, String> {
    crate::guard::guard_string(|| {
        if bytes.len() > MAX_OPDS_BYTES {
            return Err("opds catalog too large".to_string());
        }
        let root = crate::json::parse_json(bytes)?;
        let mut catalog = OpdsCatalog::default();
        if let Some(metadata) = root.get("metadata") {
            catalog.title = metadata
                .get("title")
                .and_then(|v| v.as_text())
                .unwrap_or_default();
            catalog.id = metadata
                .get("identifier")
                .and_then(|v| v.as_text())
                .unwrap_or_default();
            catalog.updated = metadata.get("modified").and_then(|v| v.as_text());
            catalog.total_results = metadata.get("numberOfItems").and_then(|v| match v {
                crate::json::Json::Num(n) if *n >= 0.0 => Some(*n as u64),
                _ => None,
            });
        }
        for link in root.get("links").map(|v| v.as_arr()).unwrap_or(&[]) {
            if let Some(link) = opds2_link(link) {
                if catalog.links.len() < 1024 {
                    catalog.links.push(link);
                }
            }
        }
        fn push_publications(
            items: &[crate::json::Json],
            catalog: &mut OpdsCatalog,
        ) -> Result<(), String> {
            for item in items {
                if catalog.entries.len() >= MAX_OPDS_ENTRIES {
                    return Err("opds entry count".to_string());
                }
                catalog.entries.push(opds2_publication(item));
            }
            Ok(())
        }
        fn push_navigation(
            items: &[crate::json::Json],
            catalog: &mut OpdsCatalog,
        ) -> Result<(), String> {
            for item in items {
                if catalog.entries.len() >= MAX_OPDS_ENTRIES {
                    return Err("opds entry count".to_string());
                }
                if let Some(link) = opds2_link(item) {
                    catalog.entries.push(OpdsEntry {
                        title: link.title.clone().unwrap_or_default(),
                        navigation: Some(link.href),
                        ..OpdsEntry::default()
                    });
                }
            }
            Ok(())
        }
        if let Some(items) = root.get("publications") {
            push_publications(items.as_arr(), &mut catalog)?;
        }
        if let Some(items) = root.get("navigation") {
            push_navigation(items.as_arr(), &mut catalog)?;
        }
        for group in root.get("groups").map(|v| v.as_arr()).unwrap_or(&[]) {
            if let Some(items) = group.get("publications") {
                push_publications(items.as_arr(), &mut catalog)?;
            }
            if let Some(items) = group.get("navigation") {
                push_navigation(items.as_arr(), &mut catalog)?;
            }
        }
        // Facet links are catalogue-level navigation aids.
        for facet in root.get("facets").map(|v| v.as_arr()).unwrap_or(&[]) {
            for link in facet.get("links").map(|v| v.as_arr()).unwrap_or(&[]) {
                if let Some(link) = opds2_link(link) {
                    if catalog.links.len() < 1024 {
                        catalog.links.push(link);
                    }
                }
            }
        }
        Ok(catalog)
    })
}

fn opds2_link(link: &crate::json::Json) -> Option<OpdsLink> {
    let href = link.get("href").and_then(|v| v.as_str())?;
    let rels = link.get("rel").map(|v| v.as_texts()).unwrap_or_default();
    Some(OpdsLink {
        rel: rels.join(" "),
        href: href.chars().take(MAX_FIELD_CHARS).collect(),
        media_type: link
            .get("type")
            .and_then(|v| v.as_str())
            .map(|s| s.to_string()),
        title: link.get("title").and_then(|v| v.as_text()),
    })
}

fn opds2_publication(item: &crate::json::Json) -> OpdsEntry {
    let metadata = item
        .get("metadata")
        .cloned()
        .unwrap_or(crate::json::Json::Null);
    let mut entry = OpdsEntry {
        id: metadata
            .get("identifier")
            .and_then(|v| v.as_text())
            .unwrap_or_default(),
        title: metadata
            .get("title")
            .and_then(|v| v.as_text())
            .unwrap_or_default(),
        authors: metadata
            .get("author")
            .map(|v| v.as_texts())
            .unwrap_or_default(),
        summary: metadata.get("description").and_then(|v| v.as_text()),
        language: metadata.get("language").and_then(|v| v.as_text()),
        publisher: metadata.get("publisher").and_then(|v| v.as_text()),
        issued: metadata.get("published").and_then(|v| v.as_text()),
        updated: metadata.get("modified").and_then(|v| v.as_text()),
        categories: metadata
            .get("subject")
            .map(|v| v.as_texts())
            .unwrap_or_default(),
        ..OpdsEntry::default()
    };
    if entry.authors.len() > 256 {
        entry.authors.truncate(256);
    }
    if entry.categories.len() > 256 {
        entry.categories.truncate(256);
    }
    for link in item.get("links").map(|v| v.as_arr()).unwrap_or(&[]) {
        let Some(link) = opds2_link(link) else {
            continue;
        };
        if link.rel.contains("acquisition") {
            if entry.acquisitions.len() < 256 {
                entry.acquisitions.push(link);
            }
        } else if link.rel.split(' ').any(|r| r == "cover") && entry.cover.is_none() {
            entry.cover = Some(link.href);
        }
    }
    // Cover images: first `images` entry is the cover, a
    // second (or a rel=thumbnail one) the thumbnail.
    for image in item.get("images").map(|v| v.as_arr()).unwrap_or(&[]) {
        let Some(link) = opds2_link(image) else {
            continue;
        };
        if link.rel.contains("thumbnail") {
            if entry.thumbnail.is_none() {
                entry.thumbnail = Some(link.href);
            }
        } else if entry.cover.is_none() {
            entry.cover = Some(link.href);
        } else if entry.thumbnail.is_none() {
            entry.thumbnail = Some(link.href);
        }
    }
    entry
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn opds2_json_catalog_parses() {
        let json = r#"{
          "metadata": {"title": "自前OPDS2", "numberOfItems": 2},
          "links": [{"rel": "self", "href": "/opds2", "type": "application/opds+json"}],
          "navigation": [{"title": "棚", "href": "/opds2/shelf", "type": "application/opds+json"}],
          "publications": [{
            "metadata": {
              "title": "自前の本", "identifier": "urn:book:1",
              "author": [{"name": "自前 太郎"}], "language": "ja",
              "publisher": "自前出版", "description": "あらすじ",
              "subject": ["小説"]
            },
            "links": [{"rel": "http://opds-spec.org/acquisition", "href": "/books/1.epub", "type": "application/epub+zip"}],
            "images": [
              {"href": "/books/1.jpg", "type": "image/jpeg"},
              {"href": "/books/1t.jpg", "type": "image/jpeg", "rel": "thumbnail"}
            ]
          }],
          "groups": [{"metadata": {"title": "特集"}, "publications": [{
            "metadata": {"title": "二冊目"},
            "links": [{"rel": "http://opds-spec.org/acquisition/open-access", "href": "/books/2.pdf", "type": "application/pdf"}]
          }]}]
        }"#;
        let cat = parse_opds_catalog(json.as_bytes()).unwrap();
        assert_eq!(cat.title, "自前OPDS2");
        assert_eq!(cat.total_results, Some(2));
        assert_eq!(cat.entries.len(), 3);
        let book = &cat.entries[0];
        assert_eq!(book.title, "自前の本");
        assert_eq!(book.authors, vec!["自前 太郎"]);
        assert_eq!(book.acquisitions[0].href, "/books/1.epub");
        assert_eq!(book.cover.as_deref(), Some("/books/1.jpg"));
        assert_eq!(book.thumbnail.as_deref(), Some("/books/1t.jpg"));
        assert_eq!(cat.entries[1].navigation.as_deref(), Some("/opds2/shelf"));
        assert_eq!(cat.entries[2].title, "二冊目");
        assert!(parse_opds2_catalog(b"{broken").is_err());
    }

    const OPDS: &str = r#"<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/terms/" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <id>urn:catalog:root</id>
  <title>自前カタログ</title>
  <updated>2026-12-08T00:00:00Z</updated>
  <opensearch:totalResults>2</opensearch:totalResults>
  <link rel="self" href="/opds" type="application/atom+xml;profile=opds-catalog"/>
  <link rel="next" href="/opds?page=2" type="application/atom+xml;profile=opds-catalog"/>
  <entry>
    <id>urn:book:1</id>
    <title>自前の本</title>
    <author><name>自前 太郎</name></author>
    <dc:language>ja</dc:language>
    <summary>あらすじ &amp; 説明</summary>
    <category term="小説"/>
    <link rel="http://opds-spec.org/acquisition" href="/books/1.epub" type="application/epub+zip"/>
    <link rel="http://opds-spec.org/image" href="/books/1.jpg" type="image/jpeg"/>
    <link rel="http://opds-spec.org/image/thumbnail" href="/books/1t.jpg" type="image/jpeg"/>
  </entry>
  <entry>
    <id>urn:shelf:1</id>
    <title>棚</title>
    <link rel="subsection" href="/opds/shelf" type="application/atom+xml;profile=opds-catalog;kind=navigation"/>
  </entry>
</feed>"#;

    #[test]
    fn opds_catalog_parses() {
        let cat = parse_opds_catalog(OPDS.as_bytes()).unwrap();
        assert_eq!(cat.title, "自前カタログ");
        assert_eq!(cat.total_results, Some(2));
        assert_eq!(cat.links.len(), 2);
        assert_eq!(cat.entries.len(), 2);
        let book = &cat.entries[0];
        assert_eq!(book.authors, vec!["自前 太郎"]);
        assert_eq!(book.language.as_deref(), Some("ja"));
        assert_eq!(book.summary.as_deref(), Some("あらすじ & 説明"));
        assert_eq!(book.acquisitions.len(), 1);
        assert_eq!(book.acquisitions[0].href, "/books/1.epub");
        assert_eq!(book.cover.as_deref(), Some("/books/1.jpg"));
        assert_eq!(book.thumbnail.as_deref(), Some("/books/1t.jpg"));
        assert_eq!(cat.entries[1].navigation.as_deref(), Some("/opds/shelf"));
        // Broken input errors, never panics.
        assert!(parse_opds_catalog(b"<feed><entry>").is_ok());
        assert!(parse_opds_catalog(&vec![b'x'; MAX_OPDS_BYTES + 1]).is_err());
    }

    /// 公開の入口の本体が、守りの入口（`guard_string`）から始まっていること。
    /// 入口を足したら、ここに加えて同じ入口を通す。
    #[test]
    fn public_entry_points_start_inside_the_guard() {
        let source = include_str!("lib.rs");
        for name in ["parse_opds_catalog", "parse_opds2_catalog"] {
            let head = format!("pub fn {name}(");
            let at = source
                .find(&head)
                .unwrap_or_else(|| panic!("{name} がない"));
            let body = &source[at..];
            let open = body.find(" {\n").expect(name);
            let after = body[open..].lines().nth(1).unwrap_or("");
            assert!(
                after.trim_start().starts_with("crate::guard::guard_string"),
                "{name} の本体が守りの入口から始まっていない: {after:?}"
            );
        }
    }
}
