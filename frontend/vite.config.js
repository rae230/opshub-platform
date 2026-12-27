import tailwindcss from "@tailwindcss/vite";
export default {
	plugins: [tailwindcss()],
	cacheDir:
		process.env.OPSHUB_TEST_SERVER === "1"
			? "node_modules/.vite-test"
			: "node_modules/.vite",
	server: {
		proxy: {
			"/api":
				process.env.OPSHUB_TEST_SERVER === "1"
					? "http://127.0.0.1:18011"
					: "http://127.0.0.1:8011",
		},
	},
};
