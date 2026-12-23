export default {
	webServer: {
		command: "npm run dev -- --strictPort",
		url: "http://localhost:5173",
	},
	use: { baseURL: "http://localhost:5173" },
	timeout: 15000,
};
