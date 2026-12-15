-- The drafts' review markers (report/README.md, "Markers in the drafts") as coloured dots in the
-- PDF. The PDF's Times face has no emoji, so LuaLaTeX would drop them with a warning; Word draws
-- the emoji itself, so the filter leaves every other format alone.
local colours = {
  ["🔴"] = "red",
  ["🟡"] = "markeryellow",
  ["🔵"] = "blue",
}

local function dot(colour)
  return pandoc.RawInline("latex", "\\textcolor{" .. colour .. "}{\\large\\textbullet}")
end

function Str(el)
  if not FORMAT:match("latex") then
    return nil
  end
  local out, rest, found = {}, el.text, false
  while #rest > 0 do
    local first, first_end, colour = nil, nil, nil
    for marker, c in pairs(colours) do
      local s, e = rest:find(marker, 1, true)
      if s and (not first or s < first) then
        first, first_end, colour = s, e, c
      end
    end
    if not first then
      break
    end
    found = true
    if first > 1 then
      table.insert(out, pandoc.Str(rest:sub(1, first - 1)))
    end
    table.insert(out, dot(colour))
    rest = rest:sub(first_end + 1)
  end
  if not found then
    return nil
  end
  if #rest > 0 then
    table.insert(out, pandoc.Str(rest))
  end
  return out
end
