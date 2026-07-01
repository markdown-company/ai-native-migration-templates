-- doc-type.lua — maps `documenttype:` frontmatter to template booleans
-- ====================================================================
-- Usage:  pandoc letter.md --lua-filter=doc-type.lua
--
-- The template checks $if(is-letter)$ / $if(is-report)$ instead of
-- inferring layout from implicit fields like recipient or title.
--
-- Frontmatter:           Template renders:
--   documenttype: letter    $if(is-letter)$ → letter address block
--   documenttype: report    $if(is-report)$ → report title block
--   (no documenttype)       body only (no special layout)
-- ====================================================================

function Meta(m)
  if m.documenttype then
    local dt = pandoc.utils.stringify(m.documenttype):lower()
    if dt == 'letter' then
      m['is-letter'] = pandoc.MetaBool(true)
    elseif dt == 'report' then
      m['is-report'] = pandoc.MetaBool(true)
    end
  end
  return m
end
