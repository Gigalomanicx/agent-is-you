-- Pairs for the native editor. Each level allocates its own object slots.
local sprite_prefix = "__NAMESPACE__" .. "_"
local pairspec = {
  -- @entries
}

local function register()
  local db, order, index = editor_objlist, editor_objlist_order, editor_objlist_reference
  if not (db and order and index) then return false end

  local names, ordered = {}, {}
  for id, item in pairs(db) do names[item.name] = id end
  for _, name in ipairs(order) do ordered[name] = true end

  -- Check the whole set before adding anything. Never displace another mod.
  local entries = {}
  for _, spec in ipairs(pairspec) do
    for offset = 0, 1 do
      local word = offset == 1
      local prefix = word and "text_" or ""
      local id = spec[1] + offset
      local name = prefix .. spec[2]
      local sprite = prefix .. sprite_prefix .. spec[2]
      if (db[id] and (db[id].name ~= name or db[id].sprite ~= sprite))
         or (names[name] and names[name] ~= id)
         or (index[name] and index[name] ~= id) then
        print(sprite_prefix .. "editor entry already in use: " .. name)
        return true
      end
      entries[#entries+1] = {id, {
        name = name,
        sprite = sprite,
        sprite_in_root = true,
        unittype = word and "text" or "object",
        type = 0,
        tiling = word and -1 or spec[3],
        layer = word and 20 or spec[4],
        colour = word and {0, 1} or {0, 3},
        colour_active = word and {0, 3} or nil,
        tags = {spec[5]},
      }}
    end
  end

  for _, entry in ipairs(entries) do
    local id, item = entry[1], entry[2]
    db[id] = db[id] or item
    index[item.name] = id
    if not ordered[item.name] then order[#order+1] = item.name end
  end
  return true
end

-- Some builds load user scripts before building the editor database.
if not register() and mod_hook_functions and mod_hook_functions.always then
  local ready = false
  table.insert(mod_hook_functions.always, function()
    if not ready then ready = register() end
  end)
end
