bool picture_pipeline(Context& c,ProgramGpu& p,const uint32_t* vs,size_t vsbytes,const uint32_t* ps,size_t psbytes,bool raster,const SiteState& state){
    VkShaderModuleCreateInfo mi{};mi.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO;mi.codeSize=vsbytes;mi.pCode=vs;CHECK(vkCreateShaderModule(c.d,&mi,nullptr,&p.vs));mi.codeSize=psbytes;mi.pCode=ps;CHECK(vkCreateShaderModule(c.d,&mi,nullptr,&p.ps));
    const VkDescriptorSetLayoutBinding bindings[]{{0,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr},{1,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr},{2,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr},{3,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr}};
    VkDescriptorSetLayoutCreateInfo li{};li.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO;li.bindingCount=4;li.pBindings=bindings;CHECK(vkCreateDescriptorSetLayout(c.d,&li,nullptr,&p.set_layout));
    VkPipelineLayoutCreateInfo pl{};pl.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO;pl.setLayoutCount=1;pl.pSetLayouts=&p.set_layout;CHECK(vkCreatePipelineLayout(c.d,&pl,nullptr,&p.layout));
    VkPipelineShaderStageCreateInfo stages[2]{};stages[0].sType=stages[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[0].module=p.vs;stages[1].module=p.ps;stages[0].pName=stages[1].pName="main";
    using V=galaxy360::picture_draw::Vertex;static_assert(sizeof(V)==48);
    VkVertexInputBindingDescription stream{0,sizeof(V),VK_VERTEX_INPUT_RATE_VERTEX};
    VkVertexInputAttributeDescription attrs[3]{{0,0,VK_FORMAT_R32G32B32_SFLOAT,offsetof(V,position)},{2,0,VK_FORMAT_R32G32_SFLOAT,offsetof(V,uv)},{1,0,VK_FORMAT_R32G32B32A32_SFLOAT,offsetof(V,colour)}};
    VkPipelineVertexInputStateCreateInfo vi{};vi.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO;vi.vertexBindingDescriptionCount=1;vi.pVertexBindingDescriptions=&stream;vi.vertexAttributeDescriptionCount=raster?3u:2u;vi.pVertexAttributeDescriptions=attrs;
    VkPipelineInputAssemblyStateCreateInfo ia{};ia.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO;ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkViewport vp{0,0,float(side),float(side),0,1};VkRect2D sc{{0,0},{side,side}};VkPipelineViewportStateCreateInfo v{};v.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO;v.viewportCount=v.scissorCount=1;v.pViewports=&vp;v.pScissors=&sc;
    VkPipelineColorBlendStateCreateInfo cb{};cb.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO;cb.attachmentCount=1;cb.pAttachments=&state.colour;
    VkGraphicsPipelineCreateInfo g{};g.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO;g.stageCount=2;g.pStages=stages;g.pVertexInputState=&vi;g.pInputAssemblyState=&ia;g.pViewportState=&v;g.pRasterizationState=&state.raster;g.pMultisampleState=&state.multisample;g.pDepthStencilState=&state.depth;g.pColorBlendState=&cb;g.layout=p.layout;g.renderPass=c.pass;
    CHECK(vkCreateGraphicsPipelines(c.d,VK_NULL_HANDLE,1,&g,nullptr,&p.pipeline));return true;
}
