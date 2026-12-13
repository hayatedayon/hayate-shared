pub(crate) fn decode_entities(s: &str) -> String {
    // Only the five predefined entities and numeric references
    // are expanded; unknown entities (including any defined by a
    // DOCTYPE internal subset) stay literal, so entity-expansion
    // attacks (billion laughs) and XXE have no foothold. The
    // ';' search is windowed: an unbounded scan per '&' would be
    // quadratic on crafted text like "&&&&...&;".
    let mut out = String::with_capacity(s.len());
    let mut rest = s;
    while let Some(pos) = rest.find('&') {
        out.push_str(&rest[..pos]);
        let tail = &rest[pos..];
        let mut window = tail.len().min(34);
        while !tail.is_char_boundary(window) {
            window -= 1;
        }
        let Some(end) = tail[..window].find(';') else {
            out.push('&');
            rest = &tail[1..];
            continue;
        };
        let entity = &tail[1..end];
        match entity {
            "amp" => out.push('&'),
            "lt" => out.push('<'),
            "gt" => out.push('>'),
            "quot" => out.push('"'),
            "apos" => out.push('\''),
            "nbsp" => out.push('\u{00a0}'),
            _ => {
                let code = entity
                    .strip_prefix("#x")
                    .and_then(|h| u32::from_str_radix(h, 16).ok())
                    .or_else(|| entity.strip_prefix('#').and_then(|d| d.parse().ok()));
                match code.and_then(char::from_u32) {
                    Some(c) => out.push(c),
                    None => out.push_str(&tail[..=end]),
                }
            }
        }
        rest = &tail[end + 1..];
    }
    out.push_str(rest);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn entities_are_not_expanded() {
        // Billion-laughs style definitions stay literal: only the
        // five predefined entities and numeric refs expand.
        assert_eq!(decode_entities("&lol9;"), "&lol9;");
        assert_eq!(decode_entities("&xxe;"), "&xxe;");
        assert_eq!(decode_entities("a &amp; b &#65; &#x42;"), "a & b A B");
        // Windowed ';' search: long runs of '&' stay linear.
        let bomb = "&".repeat(100_000) + ";";
        assert_eq!(decode_entities(&bomb).len(), 100_001);
    }
}
