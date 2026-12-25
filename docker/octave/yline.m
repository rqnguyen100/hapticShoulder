function h = yline (v, style, label)
  % Draws the line and its label; returns a struct for the alignment settings.
  plot (xlim (), [v v], style); text (mean (xlim ()) / 4, v, label);
  h = struct ();
end
