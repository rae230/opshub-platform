export default {
	webServer: process.env.STACK_URL
		? undefined
		: {
				command: "npm run dev -- --strictPort --port 15173",
				url: "http://localhost:15173",
			},
	use: {
		baseURL: process.env.STACK_URL || "http://localhost:15173",
		launchOptions: process.env.STAGING_PIN
			? {
					args: [
						`--ignore-certificate-errors-spki-list=${process.env.STAGING_PIN}`,
					],
				}
			: {},
	},
	timeout: 15000,
};
