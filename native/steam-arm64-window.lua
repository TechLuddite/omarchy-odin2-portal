-- The initial ARM64 client window clips its QR/login controls at Portal scale.
-- Apply only to the sign-in dialog; leave other Steam windows to Omarchy.
o.window({ class = "^steam$", title = "^Sign in to Steam$" }, {
  float = true,
  center = true,
  size = { 900, 560 },
})

-- Stock Omarchy asks for 1100x700, exceeding the Portal's 667px Touch work
-- area before borders. A monitor-relative height leaves room for both bars.
-- Keep this scoped to the main client; game and dialog rules are unchanged.
o.window({ class = "^steam$", title = "^Steam$" }, {
  center = true,
  size = { "(monitor_w*0.86)", "(monitor_h*0.86)" },
})
