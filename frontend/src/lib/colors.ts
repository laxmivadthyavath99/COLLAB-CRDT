export const USER_COLORS = [
  "#E040FB", // purple
  "#00BCD4", // cyan
  "#FF6B6B", // coral
  "#69DB7C", // green
  "#FFD43B", // yellow
  "#74C0FC", // blue
  "#FF922B", // orange
  "#F783AC", // pink
];

export function getRandomColor(): string {
  return USER_COLORS[Math.floor(Math.random() * USER_COLORS.length)];
}

export function getInitials(username: string): string {
  return username
    .split(" ")
    .map((w) => w[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
}
