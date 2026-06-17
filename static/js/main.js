/**
 * Toggle password field visibility (eye icon button).
 */
function toggleVis(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;

  const isPassword = input.type === "password";
  input.type = isPassword ? "text" : "password";

  const icon = btn.querySelector("i");
  if (icon) {
    icon.className = isPassword ? "bi bi-eye-slash" : "bi bi-eye";
  }
}
