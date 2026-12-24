function h = xline (v, style, label)
  % Draws the line and its label; returns a struct for the alignment settings.
  plot ([v v], ylim (), style); text (v, mean (ylim ()), label, "rotation", 90);
  h = struct ();
end
